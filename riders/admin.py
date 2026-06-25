from django.contrib import admin
from .models import RiderProfile


@admin.register(RiderProfile)
class RiderProfileAdmin(admin.ModelAdmin):
    list_display = ['user', 'vehicle_type', 'vehicle_plate', 'status', 'is_available', 'total_deliveries', 'average_rating']
    list_filter = ['status', 'vehicle_type', 'is_available']
    search_fields = ['user__email', 'user__first_name', 'user__last_name', 'vehicle_plate']
    readonly_fields = ['approved_at', 'total_deliveries', 'average_rating']
