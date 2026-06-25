from rest_framework import serializers
from .models import Wallet, WalletTransaction, PlatformWallet


class WalletTransactionSerializer(serializers.ModelSerializer):
    class Meta:
        model = WalletTransaction
        fields = ['id', 'transaction_type', 'amount', 'description', 'status',
                  'bank_name', 'account_number', 'account_name', 'created_at']


class WalletSerializer(serializers.ModelSerializer):
    recent_transactions = serializers.SerializerMethodField()

    class Meta:
        model = Wallet
        fields = ['id', 'balance', 'total_earned', 'total_withdrawn',
                  'recent_transactions', 'updated_at']

    def get_recent_transactions(self, obj):
        return WalletTransactionSerializer(obj.transactions.all()[:10], many=True).data


class PlatformWalletSerializer(serializers.ModelSerializer):
    class Meta:
        model = PlatformWallet
        fields = ['balance', 'total_received', 'total_disbursed', 'updated_at']


class WithdrawalSerializer(serializers.Serializer):
    amount = serializers.DecimalField(max_digits=12, decimal_places=2)
    bank_name = serializers.CharField(max_length=100)
    account_number = serializers.CharField(max_length=20)
    account_name = serializers.CharField(max_length=200)

    def validate_amount(self, value):
        if value <= 0:
            raise serializers.ValidationError('Amount must be positive.')
        return value


class DisburseToRiderSerializer(serializers.Serializer):
    rider_user_id = serializers.UUIDField()
    amount = serializers.DecimalField(max_digits=12, decimal_places=2)
    description = serializers.CharField(required=False, default='', allow_blank=True)
    delivery_id = serializers.UUIDField(required=False)

    def validate_amount(self, value):
        if value <= 0:
            raise serializers.ValidationError('Amount must be positive.')
        return value
