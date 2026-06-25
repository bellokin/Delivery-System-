from rest_framework import generics, status, permissions
from rest_framework.response import Response
from rest_framework.views import APIView
from django.utils import timezone
from drf_spectacular.utils import extend_schema
from decimal import Decimal

from .models import Payment
from .serializers import PaymentSerializer, InitiatePaymentSerializer, VerifyPaymentSerializer
from .paystack import initialize_transaction, verify_transaction
from deliveries.models import Delivery
from wallet.models import Wallet, WalletTransaction, PlatformWallet
from notifications.utils import send_notification


class InitiatePaymentView(APIView):
    """Customer initiates payment for a delivery."""

    @extend_schema(request=InitiatePaymentSerializer, tags=['Payments'])
    def post(self, request):
        serializer = InitiatePaymentSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            delivery = Delivery.objects.get(
                pk=serializer.validated_data['delivery_id'],
                created_by=request.user
            )
        except Delivery.DoesNotExist:
            return Response({'error': 'Delivery not found.'}, status=404)

        if delivery.payment_status == 'paid':
            return Response({'error': 'Delivery is already paid.'}, status=400)

        method = serializer.validated_data['method']

        # ── CASH ──────────────────────────────────────────────
        if method == 'cash':
            payment = Payment.objects.create(
                user=request.user, delivery=delivery,
                amount=delivery.delivery_fee, method='cash', status='pending'
            )
            return Response({
                'message': 'Cash payment recorded. Pay the rider upon delivery.',
                'payment': PaymentSerializer(payment).data
            }, status=status.HTTP_201_CREATED)

        # ── WALLET ────────────────────────────────────────────
        if method == 'wallet':
            customer_wallet, _ = Wallet.objects.get_or_create(user=request.user)
            if customer_wallet.balance < delivery.delivery_fee:
                return Response({'error': 'Insufficient wallet balance.'}, status=400)

            # Deduct from customer wallet
            customer_wallet.balance -= delivery.delivery_fee
            customer_wallet.save()

            # Credit platform wallet
            platform = PlatformWallet.get()
            platform.balance += delivery.delivery_fee
            platform.total_received += delivery.delivery_fee
            platform.save()

            payment = Payment.objects.create(
                user=request.user, delivery=delivery,
                amount=delivery.delivery_fee, method='wallet',
                status='success', paid_at=timezone.now()
            )
            delivery.payment_status = 'paid'
            delivery.save()

            WalletTransaction.objects.create(
                wallet=customer_wallet,
                transaction_type='debit',
                amount=delivery.delivery_fee,
                description=f'Payment for delivery {delivery.id}',
                reference=str(payment.id),
                status='completed'
            )

            send_notification(
                user=request.user, title='Payment Successful',
                message=f'₦{delivery.delivery_fee} paid for your delivery. Funds held by platform until delivery is complete.',
                notification_type='payment'
            )

            return Response({
                'message': 'Payment successful via wallet. Funds held by platform.',
                'payment': PaymentSerializer(payment).data
            }, status=status.HTTP_201_CREATED)

        # ── PAYSTACK ──────────────────────────────────────────
        paystack_data, reference = initialize_transaction(
            email=request.user.email,
            amount_naira=float(delivery.delivery_fee),
            callback_url=serializer.validated_data.get('callback_url')
        )

        if not paystack_data.get('status'):
            return Response({'error': 'Payment initialization failed.', 'details': paystack_data}, status=400)

        payment = Payment.objects.create(
            user=request.user, delivery=delivery,
            amount=delivery.delivery_fee, method='paystack', status='pending',
            paystack_reference=reference,
            paystack_access_code=paystack_data['data'].get('access_code'),
            paystack_authorization_url=paystack_data['data'].get('authorization_url'),
            paystack_response=paystack_data
        )

        return Response({
            'message': 'Redirect user to authorization_url to complete payment.',
            'payment': PaymentSerializer(payment).data,
            'authorization_url': paystack_data['data'].get('authorization_url'),
            'reference': reference,
        }, status=status.HTTP_201_CREATED)


class VerifyPaymentView(APIView):
    """Verify a Paystack payment after redirect — credits platform wallet."""

    @extend_schema(request=VerifyPaymentSerializer, tags=['Payments'])
    def post(self, request):
        serializer = VerifyPaymentSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        reference = serializer.validated_data['reference']

        try:
            payment = Payment.objects.get(paystack_reference=reference, user=request.user)
        except Payment.DoesNotExist:
            return Response({'error': 'Payment not found.'}, status=404)

        if payment.status == 'success':
            return Response({'message': 'Payment already verified.', 'payment': PaymentSerializer(payment).data})

        result = verify_transaction(reference)

        if result.get('data', {}).get('status') == 'success':
            payment.status = 'success'
            payment.paid_at = timezone.now()
            payment.paystack_response = result
            payment.save()

            delivery = payment.delivery
            delivery.payment_status = 'paid'
            delivery.save()

            # ✅ Money goes to PLATFORM WALLET — admin disburses to rider later
            platform = PlatformWallet.get()
            platform.balance += payment.amount
            platform.total_received += payment.amount
            platform.save()

            send_notification(
                user=payment.user, title='Payment Confirmed ✅',
                message=f'₦{payment.amount} received. Funds are held securely until your delivery is completed. Admin will release payment to the rider.',
                notification_type='payment'
            )

            return Response({
                'message': 'Payment verified. Funds held by platform pending delivery completion.',
                'payment': PaymentSerializer(payment).data
            })
        else:
            payment.status = 'failed'
            payment.paystack_response = result
            payment.save()
            return Response({'error': 'Payment verification failed.', 'details': result}, status=400)


class PaymentListView(generics.ListAPIView):
    serializer_class = PaymentSerializer

    @extend_schema(tags=['Payments'])
    def get_queryset(self):
        user = self.request.user
        if user.role == 'admin':
            return Payment.objects.all().select_related('user', 'delivery')
        return Payment.objects.filter(user=user).select_related('delivery')


class PaymentDetailView(generics.RetrieveAPIView):
    serializer_class = PaymentSerializer

    @extend_schema(tags=['Payments'])
    def get_queryset(self):
        user = self.request.user
        if user.role == 'admin':
            return Payment.objects.all()
        return Payment.objects.filter(user=user)
