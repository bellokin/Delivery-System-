from rest_framework import generics, status, permissions
from rest_framework.response import Response
from rest_framework.views import APIView
from django.utils import timezone
from drf_spectacular.utils import extend_schema

from delivery_system.email import send_password_reset_email
from notifications.utils import send_notification

from .models import RiderProfile
from .serializers import (
    RiderProfileSerializer,
    RiderRegisterSerializer,
    RiderApprovalSerializer,
    RiderLocationSerializer
)

from authentication.permissions import IsAdmin, IsRider


class RiderRegisterView(APIView):
    """Register the authenticated user as a rider."""

    @extend_schema(request=RiderRegisterSerializer, tags=['Riders'])
    def post(self, request):
        if request.user.role not in ['customer', 'rider']:
            return Response(
                {'error': 'Only customers can apply to become riders.'},
                status=400
            )

        if hasattr(request.user, 'rider_profile'):
            return Response(
                {'error': 'Rider profile already exists.'},
                status=400
            )

        serializer = RiderRegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        profile = serializer.save(user=request.user)

        request.user.role = 'rider'
        request.user.save()

        return Response(
            {
                'message': 'Rider application submitted. Awaiting admin approval.',
                'profile': RiderProfileSerializer(profile).data
            },
            status=status.HTTP_201_CREATED
        )


class RiderProfileView(generics.RetrieveUpdateAPIView):
    """Get or update the current rider's profile."""

    serializer_class = RiderProfileSerializer
    permission_classes = [permissions.IsAuthenticated, IsRider]

    @extend_schema(tags=['Riders'])
    def get_object(self):
        return self.request.user.rider_profile


class RiderLocationUpdateView(APIView):
    """Update rider's current GPS location."""

    permission_classes = [permissions.IsAuthenticated, IsRider]

    @extend_schema(request=RiderLocationSerializer, tags=['Riders'])
    def patch(self, request):
        profile = request.user.rider_profile

        serializer = RiderLocationSerializer(
            profile,
            data=request.data,
            partial=True
        )

        serializer.is_valid(raise_exception=True)
        serializer.save()

        return Response({
            'message': 'Location updated.',
            'data': serializer.data
        })


# =========================
# Admin Views
# =========================

class PendingRidersView(generics.ListAPIView):
    """Admin: list all pending rider applications."""

    serializer_class = RiderProfileSerializer
    permission_classes = [permissions.IsAuthenticated, IsAdmin]

    @extend_schema(tags=['Admin - Riders'])
    def get_queryset(self):
        return RiderProfile.objects.filter(
            status='pending'
        ).select_related('user')


class AllRidersView(generics.ListAPIView):
    """Admin: list all riders."""

    serializer_class = RiderProfileSerializer
    permission_classes = [permissions.IsAuthenticated, IsAdmin]

    @extend_schema(tags=['Admin - Riders'])
    def get_queryset(self):
        status_filter = self.request.query_params.get('status')

        qs = RiderProfile.objects.select_related('user')

        if status_filter:
            qs = qs.filter(status=status_filter)

        return qs


class ApproveRiderView(APIView):
    """Admin: approve a rider application."""

    permission_classes = [permissions.IsAuthenticated, IsAdmin]

    @extend_schema(request=RiderApprovalSerializer, tags=['Admin - Riders'])
    def patch(self, request, pk):
        try:
            profile = RiderProfile.objects.get(pk=pk)
        except RiderProfile.DoesNotExist:
            return Response(
                {'error': 'Rider not found.'},
                status=404
            )

        serializer = RiderApprovalSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        profile.status = 'approved'
        profile.approved_by = request.user
        profile.approved_at = timezone.now()
        profile.admin_notes = serializer.validated_data.get(
            'admin_notes',
            ''
        )
        profile.save()

        # In-app notification
        send_notification(
            user=profile.user,
            title='Application Approved',
            message='Your rider application has been approved! You can now accept deliveries.',
            notification_type='system'
        )

        # Email notification
        try:
            send_rider_approval_email(
                profile.user,
                approved=True
            )
        except Exception as e:
            print(f"Failed to send approval email: {str(e)}")

        return Response({
            'message': 'Rider approved.',
            'profile': RiderProfileSerializer(profile).data
        })


class RejectRiderView(APIView):
    """Admin: reject a rider application."""

    permission_classes = [permissions.IsAuthenticated, IsAdmin]

    @extend_schema(request=RiderApprovalSerializer, tags=['Admin - Riders'])
    def patch(self, request, pk):
        try:
            profile = RiderProfile.objects.get(pk=pk)
        except RiderProfile.DoesNotExist:
            return Response(
                {'error': 'Rider not found.'},
                status=404
            )

        serializer = RiderApprovalSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        profile.status = 'rejected'
        profile.admin_notes = serializer.validated_data.get(
            'admin_notes',
            ''
        )
        profile.save()

        # In-app notification
        send_notification(
            user=profile.user,
            title='Application Rejected',
            message=f'Your rider application was not approved. Reason: {profile.admin_notes}',
            notification_type='system'
        )

        # Email notification
        try:
            send_rider_approval_email(
                profile.user,
                approved=False,
                reason=profile.admin_notes
            )
        except Exception as e:
            print(f"Failed to send rejection email: {str(e)}")

        return Response({
            'message': 'Rider rejected.',
            'profile': RiderProfileSerializer(profile).data
        })