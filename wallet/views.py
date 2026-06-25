from rest_framework import status, permissions
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.generics import ListAPIView
from drf_spectacular.utils import extend_schema
from decimal import Decimal

from .models import Wallet, WalletTransaction, PlatformWallet
from .serializers import (
    WalletSerializer, WalletTransactionSerializer,
    WithdrawalSerializer, DisburseToRiderSerializer, PlatformWalletSerializer
)
from authentication.models import User
from authentication.permissions import IsAdmin
from notifications.utils import send_notification


class WalletView(APIView):
    """Get current user's wallet balance and recent transactions."""

    @extend_schema(tags=['Wallet'])
    def get(self, request):
        wallet, _ = Wallet.objects.get_or_create(user=request.user)
        return Response(WalletSerializer(wallet).data)


class WalletTransactionListView(ListAPIView):
    serializer_class = WalletTransactionSerializer

    @extend_schema(tags=['Wallet'])
    def get_queryset(self):
        wallet, _ = Wallet.objects.get_or_create(user=self.request.user)
        return wallet.transactions.all()


class WithdrawView(APIView):
    """Rider requests a withdrawal from their wallet balance."""

    @extend_schema(request=WithdrawalSerializer, tags=['Wallet'])
    def post(self, request):
        serializer = WithdrawalSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        wallet, _ = Wallet.objects.get_or_create(user=request.user)
        amount = serializer.validated_data['amount']

        if wallet.balance < amount:
            return Response({'error': 'Insufficient wallet balance.'}, status=400)

        wallet.balance -= amount
        wallet.total_withdrawn += amount
        wallet.save()

        txn = WalletTransaction.objects.create(
            wallet=wallet,
            transaction_type='withdrawal',
            amount=amount,
            description='Withdrawal request',
            status='pending',
            bank_name=serializer.validated_data['bank_name'],
            account_number=serializer.validated_data['account_number'],
            account_name=serializer.validated_data['account_name'],
        )

        send_notification(
            user=request.user,
            title='Withdrawal Requested',
            message=f'Your withdrawal of ₦{amount} is pending admin processing.',
            notification_type='payment'
        )

        return Response({
            'message': 'Withdrawal request submitted. Admin will process it.',
            'transaction': WalletTransactionSerializer(txn).data
        }, status=status.HTTP_201_CREATED)


# ─── ADMIN ONLY ───────────────────────────────────────────────

class PlatformWalletView(APIView):
    """Admin: view the platform wallet balance."""
    permission_classes = [permissions.IsAuthenticated, IsAdmin]

    @extend_schema(tags=['Admin - Wallet'])
    def get(self, request):
        pw = PlatformWallet.get()
        return Response(PlatformWalletSerializer(pw).data)


class DisburseToRiderView(APIView):
    """
    Admin manually sends money from the platform wallet to a rider's wallet.
    This is called after a delivery is completed and payment verified.
    """
    permission_classes = [permissions.IsAuthenticated, IsAdmin]

    @extend_schema(request=DisburseToRiderSerializer, tags=['Admin - Wallet'])
    def post(self, request):
        serializer = DisburseToRiderSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        amount = Decimal(str(serializer.validated_data['amount']))
        rider_user_id = serializer.validated_data['rider_user_id']
        description = serializer.validated_data.get('description', '')
        delivery_id = serializer.validated_data.get('delivery_id')

        # Check platform wallet has enough
        platform = PlatformWallet.get()
        if platform.balance < amount:
            return Response({
                'error': f'Platform wallet balance (₦{platform.balance}) is insufficient.'
            }, status=400)

        # Get rider
        try:
            rider_user = User.objects.get(pk=rider_user_id, role='rider')
        except User.DoesNotExist:
            return Response({'error': 'Rider not found.'}, status=404)

        # Deduct from platform
        platform.balance -= amount
        platform.total_disbursed += amount
        platform.save()

        # Credit rider wallet
        rider_wallet, _ = Wallet.objects.get_or_create(user=rider_user)
        rider_wallet.balance += amount
        rider_wallet.total_earned += amount
        rider_wallet.save()

        ref = str(delivery_id) if delivery_id else f'ADMIN-{request.user.id}'
        desc = description or f'Payment from admin for delivery {delivery_id or "—"}'

        WalletTransaction.objects.create(
            wallet=rider_wallet,
            transaction_type='disbursement',
            amount=amount,
            description=desc,
            reference=ref,
            status='completed',
        )

        # Update rider total deliveries if delivery_id given
        if delivery_id:
            try:
                rider_user.rider_profile.total_deliveries += 1
                rider_user.rider_profile.save(update_fields=['total_deliveries'])
            except Exception:
                pass

        send_notification(
            user=rider_user,
            title='Payment Received',
            message=f'₦{amount} has been credited to your wallet by admin. {desc}',
            notification_type='payment'
        )

        return Response({
            'message': f'₦{amount} disbursed to {rider_user.full_name or rider_user.email}.',
            'platform_balance_remaining': str(platform.balance),
            'rider_new_balance': str(rider_wallet.balance),
        })


class AllRiderWalletsView(ListAPIView):
    """Admin: see all rider wallets and their balances."""
    permission_classes = [permissions.IsAuthenticated, IsAdmin]
    serializer_class = WalletSerializer

    @extend_schema(tags=['Admin - Wallet'])
    def get_queryset(self):
        return Wallet.objects.filter(user__role='rider').select_related('user')

    def list(self, request, *args, **kwargs):
        qs = self.get_queryset()
        data = []
        for w in qs:
            data.append({
                'rider_id': str(w.user.id),
                'rider_name': w.user.full_name or w.user.email,
                'rider_email': w.user.email,
                'balance': str(w.balance),
                'total_earned': str(w.total_earned),
                'total_withdrawn': str(w.total_withdrawn),
            })
        return Response(data)


class PendingWithdrawalsView(ListAPIView):
    """Admin: see all pending withdrawal requests across all riders."""
    permission_classes = [permissions.IsAuthenticated, IsAdmin]
    serializer_class = WalletTransactionSerializer

    @extend_schema(tags=['Admin - Wallet'])
    def get_queryset(self):
        return WalletTransaction.objects.filter(
            transaction_type='withdrawal', status='pending'
        ).select_related('wallet__user').order_by('-created_at')

    def list(self, request, *args, **kwargs):
        qs = self.get_queryset()
        data = []
        for t in qs:
            data.append({
                'transaction_id': str(t.id),
                'rider_name': t.wallet.user.full_name or t.wallet.user.email,
                'rider_email': t.wallet.user.email,
                'amount': str(t.amount),
                'bank_name': t.bank_name,
                'account_number': t.account_number,
                'account_name': t.account_name,
                'requested_at': t.created_at,
            })
        return Response(data)


class ApproveWithdrawalView(APIView):
    """Admin: mark a withdrawal as completed (i.e. bank transfer done)."""
    permission_classes = [permissions.IsAuthenticated, IsAdmin]

    @extend_schema(tags=['Admin - Wallet'])
    def patch(self, request, pk):
        try:
            txn = WalletTransaction.objects.get(pk=pk, transaction_type='withdrawal', status='pending')
        except WalletTransaction.DoesNotExist:
            return Response({'error': 'Pending withdrawal not found.'}, status=404)

        txn.status = 'completed'
        txn.save()

        send_notification(
            user=txn.wallet.user,
            title='Withdrawal Approved',
            message=f'Your withdrawal of ₦{txn.amount} to {txn.bank_name} ({txn.account_number}) has been processed.',
            notification_type='payment'
        )

        return Response({'message': 'Withdrawal marked as completed.'})
