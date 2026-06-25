from rest_framework import serializers
from .models import RiderProfile
from authentication.serializers import UserSerializer


class RiderProfileSerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)

    class Meta:
        model = RiderProfile
        fields = ['id', 'user', 'vehicle_type', 'vehicle_plate', 'license_number',
                  'license_document', 'id_document', 'status', 'is_available',
                  'current_latitude', 'current_longitude', 'total_deliveries',
                  'average_rating', 'admin_notes', 'approved_at', 'created_at']
        read_only_fields = ['id', 'status', 'total_deliveries', 'average_rating',
                            'admin_notes', 'approved_at', 'created_at']


class RiderRegisterSerializer(serializers.ModelSerializer):
    class Meta:
        model = RiderProfile
        fields = ['vehicle_type', 'vehicle_plate', 'license_number', 'license_document', 'id_document']


class RiderApprovalSerializer(serializers.Serializer):
    admin_notes = serializers.CharField(required=False, allow_blank=True)


class RiderLocationSerializer(serializers.ModelSerializer):
    class Meta:
        model = RiderProfile
        fields = ['current_latitude', 'current_longitude', 'is_available']
