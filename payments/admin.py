from django.contrib import admin
from .models import Payment


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ['id', 'user', 'delivery', 'amount', 'method', 'status', 'paid_at', 'created_at']
    list_filter = ['method', 'status']
    search_fields = ['user__email', 'paystack_reference']
    readonly_fields = ['id', 'paystack_response', 'created_at', 'updated_at']
