from rest_framework.response import Response
from rest_framework.views import APIView
from django.db.models import Count, Sum, Avg, Q
from django.utils import timezone
from datetime import timedelta
from drf_spectacular.utils import extend_schema

from authentication.permissions import IsAdmin, IsRider
from authentication.models import User
from deliveries.models import Delivery
from payments.models import Payment
from riders.models import RiderProfile
from reviews.models import Review


class AdminDashboardView(APIView):
    permission_classes = [__import__('rest_framework.permissions', fromlist=['IsAuthenticated']).IsAuthenticated, IsAdmin]

    @extend_schema(tags=['Analytics'])
    def get(self, request):
        now = timezone.now()
        thirty_days_ago = now - timedelta(days=30)

        total_deliveries = Delivery.objects.count()
        deliveries_this_month = Delivery.objects.filter(created_at__gte=thirty_days_ago).count()
        active_riders = RiderProfile.objects.filter(status='approved', is_available=True).count()
        total_riders = RiderProfile.objects.filter(status='approved').count()
        total_revenue = Payment.objects.filter(status='success').aggregate(Sum('amount'))['amount__sum'] or 0
        revenue_this_month = Payment.objects.filter(
            status='success', paid_at__gte=thirty_days_ago
        ).aggregate(Sum('amount'))['amount__sum'] or 0
        total_customers = User.objects.filter(role='customer').count()

        status_breakdown = dict(
            Delivery.objects.values('status').annotate(count=Count('id')).values_list('status', 'count')
        )

        delivered_count = status_breakdown.get('delivered', 0)
        success_rate = round((delivered_count / total_deliveries * 100), 1) if total_deliveries else 0

        return Response({
            'deliveries': {
                'total': total_deliveries,
                'this_month': deliveries_this_month,
                'by_status': status_breakdown,
                'success_rate_percent': success_rate,
            },
            'riders': {
                'total_approved': total_riders,
                'currently_available': active_riders,
                'pending_approval': RiderProfile.objects.filter(status='pending').count(),
            },
            'revenue': {
                'total': float(total_revenue),
                'this_month': float(revenue_this_month),
            },
            'customers': {
                'total': total_customers,
            },
        })


class RiderDashboardView(APIView):
    permission_classes = [__import__('rest_framework.permissions', fromlist=['IsAuthenticated']).IsAuthenticated, IsRider]

    @extend_schema(tags=['Analytics'])
    def get(self, request):
        rider = request.user.rider_profile
        deliveries = Delivery.objects.filter(assigned_rider=rider)
        earnings = Payment.objects.filter(
            delivery__assigned_rider=rider, status='success'
        ).aggregate(total=Sum('amount'))['total'] or 0

        return Response({
            'deliveries': {
                'total': deliveries.count(),
                'completed': deliveries.filter(status='delivered').count(),
                'in_progress': deliveries.filter(status__in=['accepted', 'picked_up', 'in_transit']).count(),
                'cancelled': deliveries.filter(status='cancelled').count(),
            },
            'ratings': {
                'average': float(rider.average_rating),
                'total_reviews': Review.objects.filter(rider=rider).count(),
            },
            'earnings': {
                'total': float(earnings),
                'wallet_balance': float(request.user.wallet.balance) if hasattr(request.user, 'wallet') else 0,
            },
        })
