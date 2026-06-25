from rest_framework import generics, permissions
from drf_spectacular.utils import extend_schema
from .models import Review
from .serializers import ReviewSerializer
from authentication.permissions import IsCustomer


class ReviewListCreateView(generics.ListCreateAPIView):
    serializer_class = ReviewSerializer

    @extend_schema(tags=['Reviews'])
    def get_queryset(self):
        user = self.request.user
        rider_id = self.request.query_params.get('rider_id')
        qs = Review.objects.select_related('customer', 'rider__user')
        if rider_id:
            return qs.filter(rider__id=rider_id)
        if user.role == 'customer':
            return qs.filter(customer=user)
        elif user.role == 'rider':
            return qs.filter(rider=user.rider_profile)
        return qs  # admin sees all

    def perform_create(self, serializer):
        serializer.save(customer=self.request.user)
