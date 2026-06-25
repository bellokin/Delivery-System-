from rest_framework import generics, permissions
from drf_spectacular.utils import extend_schema
from .models import SavedAddress
from .serializers import SavedAddressSerializer


class SavedAddressListCreateView(generics.ListCreateAPIView):
    serializer_class = SavedAddressSerializer

    @extend_schema(tags=['Addresses'])
    def get_queryset(self):
        return SavedAddress.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        # If marked as default, unset others
        if serializer.validated_data.get('is_default'):
            SavedAddress.objects.filter(user=self.request.user).update(is_default=False)
        serializer.save(user=self.request.user)


class SavedAddressDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = SavedAddressSerializer

    @extend_schema(tags=['Addresses'])
    def get_queryset(self):
        return SavedAddress.objects.filter(user=self.request.user)

    def perform_update(self, serializer):
        if serializer.validated_data.get('is_default'):
            SavedAddress.objects.filter(user=self.request.user).update(is_default=False)
        serializer.save()
