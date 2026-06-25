from rest_framework import serializers
from decimal import Decimal
from .models import Delivery, DeliveryTracking
from authentication.serializers import UserSerializer
from riders.serializers import RiderProfileSerializer


class DeliveryTrackingSerializer(serializers.ModelSerializer):
    class Meta:
        model = DeliveryTracking
        fields = ['id', 'status', 'latitude', 'longitude', 'description', 'timestamp']


class DeliverySerializer(serializers.ModelSerializer):
    created_by = UserSerializer(read_only=True)
    assigned_rider = RiderProfileSerializer(read_only=True)
    estimated_distance_km = serializers.ReadOnlyField()

    class Meta:
        model = Delivery
        fields = '__all__'
        read_only_fields = ['id', 'created_by', 'assigned_rider', 'status', 'payment_status',
                            'accepted_at', 'picked_up_at', 'delivered_at', 'cancelled_at',
                            'delivery_proof', 'created_at', 'updated_at']


class CreateDeliverySerializer(serializers.ModelSerializer):
    class Meta:
        model = Delivery
        fields = ['sender_name', 'receiver_name', 'sender_phone', 'receiver_phone',
                  'pickup_address', 'dropoff_address', 'pickup_latitude', 'pickup_longitude',
                  'dropoff_latitude', 'dropoff_longitude', 'package_type', 'package_weight',
                  'package_description', 'is_fragile', 'is_scheduled', 'scheduled_time',
                  'delivery_notes']

    def validate_package_weight(self, value):
        if value <= 0:
            raise serializers.ValidationError('Package weight must be greater than zero.')
        return value

    def validate(self, data):
        if data.get('is_scheduled') and not data.get('scheduled_time'):
            raise serializers.ValidationError({'scheduled_time': 'Scheduled time is required for scheduled deliveries.'})
        return data

    def calculate_delivery_fee(self, pickup_lat, pickup_lng, dropoff_lat, dropoff_lng, weight):
        """Simple fee calculation: base + distance rate + weight surcharge."""
        import math
        lat1, lon1 = math.radians(pickup_lat), math.radians(pickup_lng)
        lat2, lon2 = math.radians(dropoff_lat), math.radians(dropoff_lng)
        dlat, dlon = lat2 - lat1, lon2 - lon1
        a = math.sin(dlat/2)**2 + math.cos(lat1)*math.cos(lat2)*math.sin(dlon/2)**2
        distance_km = 6371 * 2 * math.asin(math.sqrt(a))
        base_fee = Decimal('500')          # NGN 500 base
        per_km_rate = Decimal('150')       # NGN 150/km
        weight_surcharge = Decimal(str(weight)) * Decimal('50')
        return base_fee + (Decimal(str(round(distance_km, 2))) * per_km_rate) + weight_surcharge

    def create(self, validated_data):
        fee = self.calculate_delivery_fee(
            validated_data['pickup_latitude'], validated_data['pickup_longitude'],
            validated_data['dropoff_latitude'], validated_data['dropoff_longitude'],
            validated_data['package_weight']
        )
        validated_data['delivery_fee'] = fee
        return super().create(validated_data)


class DeliveryStatusUpdateSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=Delivery.STATUS_CHOICES)
    latitude = serializers.FloatField(required=False)
    longitude = serializers.FloatField(required=False)
    description = serializers.CharField(required=False, allow_blank=True)
    cancellation_reason = serializers.CharField(required=False, allow_blank=True)


class DeliveryProofSerializer(serializers.ModelSerializer):
    class Meta:
        model = Delivery
        fields = ['delivery_proof', 'delivery_notes']


class LocationUpdateSerializer(serializers.Serializer):
    latitude = serializers.FloatField()
    longitude = serializers.FloatField()
    description = serializers.CharField(required=False, allow_blank=True)
