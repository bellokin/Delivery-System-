from rest_framework import serializers
from .models import Review
from authentication.serializers import UserSerializer


class ReviewSerializer(serializers.ModelSerializer):
    customer = UserSerializer(read_only=True)

    class Meta:
        model = Review
        fields = ['id', 'delivery', 'customer', 'rider', 'rating', 'comment', 'created_at']
        read_only_fields = ['id', 'customer', 'created_at']

    def validate_rating(self, value):
        if not 1 <= value <= 5:
            raise serializers.ValidationError('Rating must be between 1 and 5.')
        return value

    def validate(self, data):
        delivery = data.get('delivery')
        request = self.context['request']
        if delivery.created_by != request.user:
            raise serializers.ValidationError('You can only review your own deliveries.')
        if delivery.status != 'delivered':
            raise serializers.ValidationError('You can only review completed deliveries.')
        if hasattr(delivery, 'review'):
            raise serializers.ValidationError('You have already reviewed this delivery.')
        if not delivery.assigned_rider:
            raise serializers.ValidationError('No rider was assigned to this delivery.')
        data['rider'] = delivery.assigned_rider
        return data
