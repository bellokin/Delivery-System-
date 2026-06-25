from rest_framework import serializers
from .models import Payment
from deliveries.serializers import DeliverySerializer


class PaymentSerializer(serializers.ModelSerializer):
    delivery = DeliverySerializer(read_only=True)

    class Meta:
        model = Payment
        fields = ['id', 'delivery', 'amount', 'method', 'status',
                  'paystack_reference', 'paystack_authorization_url',
                  'paid_at', 'created_at']
        read_only_fields = ['id', 'amount', 'status', 'paystack_reference',
                            'paystack_authorization_url', 'paid_at', 'created_at']


class InitiatePaymentSerializer(serializers.Serializer):
    delivery_id = serializers.UUIDField()
    method = serializers.ChoiceField(choices=Payment.METHOD_CHOICES, default='paystack')
    callback_url = serializers.URLField(required=False)


class VerifyPaymentSerializer(serializers.Serializer):
    reference = serializers.CharField()
