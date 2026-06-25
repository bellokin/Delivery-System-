from rest_framework import generics, status, permissions, filters
from rest_framework.response import Response
from rest_framework.views import APIView
from django.utils import timezone
from django_filters.rest_framework import DjangoFilterBackend
from drf_spectacular.utils import extend_schema
from wallet.models import PlatformWallet, WalletTransaction

from .models import Delivery, DeliveryTracking
from .serializers import (
    DeliverySerializer, CreateDeliverySerializer, DeliveryStatusUpdateSerializer,
    DeliveryProofSerializer, LocationUpdateSerializer, DeliveryTrackingSerializer
)
from authentication.permissions import IsAdmin, IsRider, IsCustomer
from riders.models import RiderProfile
from delivery_system.email import send_delivery_status_email
from notifications.utils import send_notification
 
VALID_TRANSITIONS = {
    'pending': ['accepted', 'cancelled'],
    'accepted': ['picked_up', 'cancelled'],
    'picked_up': ['in_transit'],
    'in_transit': ['delivered', 'failed'],
    'delivered': [],
    'cancelled': [],
    'failed': [],
}

RIDER_ALLOWED_STATUSES = ['accepted', 'picked_up', 'in_transit', 'delivered', 'failed']


class DeliveryListCreateView(generics.ListCreateAPIView):
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['status', 'payment_status', 'package_type']
    search_fields = ['sender_name', 'receiver_name', 'pickup_address', 'dropoff_address']
    ordering_fields = ['created_at', 'delivery_fee']

    @extend_schema(tags=['Deliveries'])
    def get_serializer_class(self):
        if self.request.method == 'POST':
            return CreateDeliverySerializer
        return DeliverySerializer

    def get_queryset(self):
        user = self.request.user
        if user.role == 'admin':
            return Delivery.objects.all().select_related('created_by', 'assigned_rider__user')
        elif user.role == 'rider':
            return Delivery.objects.filter(
                assigned_rider=user.rider_profile
            ).select_related('created_by', 'assigned_rider__user')
        else:
            return Delivery.objects.filter(created_by=user).select_related('created_by', 'assigned_rider__user')

    def perform_create(self, serializer):
        delivery = serializer.save(created_by=self.request.user)
        DeliveryTracking.objects.create(
            delivery=delivery, status='pending',
            description='Delivery request created.', updated_by=self.request.user
        )
        send_notification(
            user=self.request.user,
            title='Delivery Created',
            message=f'Your delivery request has been created. Fee: ₦{delivery.delivery_fee}',
            notification_type='delivery'
        )


class DeliveryDetailView(generics.RetrieveUpdateDestroyAPIView):
    @extend_schema(tags=['Deliveries'])
    def get_serializer_class(self):
        return DeliverySerializer

    def get_queryset(self):
        user = self.request.user
        if user.role == 'admin':
            return Delivery.objects.all()
        elif user.role == 'rider':
            return Delivery.objects.filter(assigned_rider=user.rider_profile)
        return Delivery.objects.filter(created_by=user)

    def destroy(self, request, *args, **kwargs):
        delivery = self.get_object()
        if delivery.status not in ['pending']:
            return Response({'error': 'Only pending deliveries can be deleted.'}, status=400)
        return super().destroy(request, *args, **kwargs)


class AvailableDeliveriesView(generics.ListAPIView):
    """Riders see pending deliveries available to accept."""
    serializer_class = DeliverySerializer
    permission_classes = [permissions.IsAuthenticated, IsRider]

    @extend_schema(tags=['Deliveries'])
    def get_queryset(self):
        rider = self.request.user.rider_profile
        if rider.status != 'approved':
            return Delivery.objects.none()
        return Delivery.objects.filter(status='pending', assigned_rider=None).select_related('created_by')


class UpdateDeliveryStatusView(APIView):
    """Update delivery status through the workflow."""
    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(request=DeliveryStatusUpdateSerializer, tags=['Deliveries'])
    def patch(self, request, pk):
        try:
            delivery = Delivery.objects.get(pk=pk)
        except Delivery.DoesNotExist:
            return Response({'error': 'Delivery not found.'}, status=404)

        user = request.user
        serializer = DeliveryStatusUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        new_status = serializer.validated_data['status']

        # Permission checks
        if user.role == 'rider':
            if delivery.assigned_rider != user.rider_profile and new_status == 'accepted':
                rider = user.rider_profile
                if rider.status != 'approved':
                    return Response({'error': 'Only approved riders can accept deliveries.'}, status=403)
                delivery.assigned_rider = rider
            elif delivery.assigned_rider != user.rider_profile:
                return Response({'error': 'You are not assigned to this delivery.'}, status=403)
            if new_status not in RIDER_ALLOWED_STATUSES:
                return Response({'error': f'Riders cannot set status to {new_status}.'}, status=403)
        elif user.role == 'customer':
            if delivery.created_by != user:
                return Response({'error': 'Not your delivery.'}, status=403)
            if new_status != 'cancelled':
                return Response({'error': 'Customers can only cancel deliveries.'}, status=403)

        # Validate state machine
        allowed_next = VALID_TRANSITIONS.get(delivery.status, [])
        if new_status not in allowed_next:
            return Response({'error': f'Cannot transition from {delivery.status} to {new_status}.'}, status=400)

        # Apply status
        now = timezone.now()
        delivery.status = new_status
        if new_status == 'accepted': delivery.accepted_at = now
        elif new_status == 'picked_up': delivery.picked_up_at = now
        elif new_status == 'delivered': delivery.delivered_at = now
        elif new_status == 'cancelled':
            delivery.cancelled_at = now
            delivery.cancellation_reason = serializer.validated_data.get('cancellation_reason', '')
        delivery.save()

        # Log tracking
        DeliveryTracking.objects.create(
            delivery=delivery,
            status=new_status,
            latitude=serializer.validated_data.get('latitude'),
            longitude=serializer.validated_data.get('longitude'),
            description=serializer.validated_data.get('description', ''),
            updated_by=user
        )

        # Notify customer
        send_notification(
            user=delivery.created_by,
            title='Delivery Update',
            message=f'Your delivery status is now: {new_status.replace("_", " ").title()}',
            notification_type='delivery'
        )
        send_delivery_status_email(delivery.created_by, delivery, new_status)

        # When delivered — notify admin to disburse payment to rider
        if new_status == 'delivered' and delivery.payment_status == 'paid':
            from authentication.models import User as UserModel
            admins = UserModel.objects.filter(role='admin')
            for admin in admins:
                send_notification(
                    user=admin,
                    title='⚠️ Disbursement Required',
                    message=f'Delivery {str(delivery.id)[:8]}… is delivered & paid. '
                            f'Please disburse ₦{delivery.delivery_fee} to rider '
                            f'{delivery.assigned_rider.user.full_name or delivery.assigned_rider.user.email}.',
                    notification_type='payment'
                )

        return Response({
            'message': f'Status updated to {new_status}.',
            'delivery': DeliverySerializer(delivery).data
        })


class DeliveryTrackingView(APIView):
    """Full tracking history for a delivery."""
    

    @extend_schema(tags=['Tracking'])
    def get(self, request, pk):
        try:
            delivery = Delivery.objects.get(pk=pk)
        except Delivery.DoesNotExist:
            return Response({'error': 'Delivery not found.'}, status=404)

        user = request.user
        if user.role == 'customer' and delivery.created_by != user:
            return Response({'error': 'Access denied.'}, status=403)
        if user.role == 'rider' and delivery.assigned_rider != getattr(user, 'rider_profile', None):
            return Response({'error': 'Access denied.'}, status=403)

        history = DeliveryTracking.objects.filter(delivery=delivery)
        rider_location = None
        if delivery.assigned_rider:
            r = delivery.assigned_rider
            rider_location = {
                'latitude': r.current_latitude,
                'longitude': r.current_longitude,
                'is_available': r.is_available
            }
        return Response({
            'delivery_id': str(delivery.id),
            'current_status': delivery.status,
            'estimated_distance_km': delivery.estimated_distance_km,
            'rider_current_location': rider_location,
            'timeline': DeliveryTrackingSerializer(history, many=True).data,
        })


class LocationUpdateView(APIView):
    """Rider pushes live location during a delivery."""
    permission_classes = [permissions.IsAuthenticated, IsRider]

    @extend_schema(request=LocationUpdateSerializer, tags=['Tracking'])
    def patch(self, request, pk):
        try:
            delivery = Delivery.objects.get(pk=pk, assigned_rider=request.user.rider_profile)
        except Delivery.DoesNotExist:
            return Response({'error': 'Delivery not found or not assigned to you.'}, status=404)

        serializer = LocationUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        rider = request.user.rider_profile
        rider.current_latitude = serializer.validated_data['latitude']
        rider.current_longitude = serializer.validated_data['longitude']
        rider.save(update_fields=['current_latitude', 'current_longitude'])

        DeliveryTracking.objects.create(
            delivery=delivery,
            status=delivery.status,
            latitude=serializer.validated_data['latitude'],
            longitude=serializer.validated_data['longitude'],
            description=serializer.validated_data.get('description', 'Location update'),
            updated_by=request.user
        )
        return Response({'message': 'Location updated.'})


class UploadDeliveryProofView(APIView):
    """Rider uploads proof-of-delivery image."""
    permission_classes = [permissions.IsAuthenticated, IsRider]

    @extend_schema(request=DeliveryProofSerializer, tags=['Deliveries'])
    def patch(self, request, pk):
        try:
            delivery = Delivery.objects.get(pk=pk, assigned_rider=request.user.rider_profile)
        except Delivery.DoesNotExist:
            return Response({'error': 'Delivery not found.'}, status=404)

        serializer = DeliveryProofSerializer(delivery, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response({'message': 'Delivery proof uploaded.', 'data': serializer.data})
