from django.contrib import admin
from .models import Delivery, DeliveryTracking


@admin.register(Delivery)
class DeliveryAdmin(admin.ModelAdmin):
    list_display = ['id', 'sender_name', 'receiver_name', 'status', 'payment_status',
                    'delivery_fee', 'assigned_rider', 'created_at']
    list_filter = ['status', 'payment_status', 'package_type', 'is_scheduled']
    search_fields = ['sender_name', 'receiver_name', 'pickup_address', 'dropoff_address']
    readonly_fields = ['id', 'created_at', 'updated_at']


@admin.register(DeliveryTracking)
class DeliveryTrackingAdmin(admin.ModelAdmin):
    list_display = ['delivery', 'status', 'latitude', 'longitude', 'timestamp']
    list_filter = ['status']
