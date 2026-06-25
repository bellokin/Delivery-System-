from django.db import models
from authentication.models import User
from riders.models import RiderProfile
import uuid


class Delivery(models.Model):
    PACKAGE_TYPE_CHOICES = (
        ('document', 'Document'),
        ('small_parcel', 'Small Parcel'),
        ('medium_parcel', 'Medium Parcel'),
        ('large_parcel', 'Large Parcel'),
        ('fragile', 'Fragile'),
        ('food', 'Food'),
        ('electronics', 'Electronics'),
        ('clothing', 'Clothing'),
        ('other', 'Other'),
    )
    STATUS_CHOICES = (
        ('pending', 'Pending'),
        ('accepted', 'Accepted'),
        ('picked_up', 'Picked Up'),
        ('in_transit', 'In Transit'),
        ('delivered', 'Delivered'),
        ('cancelled', 'Cancelled'),
        ('failed', 'Failed'),
    )
    PAYMENT_STATUS_CHOICES = (
        ('unpaid', 'Unpaid'),
        ('paid', 'Paid'),
        ('refunded', 'Refunded'),
    )

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    created_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='deliveries')
    assigned_rider = models.ForeignKey(RiderProfile, on_delete=models.SET_NULL, null=True, blank=True,
                                       related_name='deliveries')
    # Sender/receiver
    sender_name = models.CharField(max_length=200)
    receiver_name = models.CharField(max_length=200)
    sender_phone = models.CharField(max_length=20)
    receiver_phone = models.CharField(max_length=20)
    # Addresses
    pickup_address = models.TextField()
    dropoff_address = models.TextField()
    pickup_latitude = models.FloatField()
    pickup_longitude = models.FloatField()
    dropoff_latitude = models.FloatField()
    dropoff_longitude = models.FloatField()
    # Package
    package_type = models.CharField(max_length=30, choices=PACKAGE_TYPE_CHOICES)
    package_weight = models.DecimalField(max_digits=8, decimal_places=2)
    package_description = models.TextField(blank=True)
    is_fragile = models.BooleanField(default=False)
    # Pricing
    delivery_fee = models.DecimalField(max_digits=10, decimal_places=2)
    # Status
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    payment_status = models.CharField(max_length=20, choices=PAYMENT_STATUS_CHOICES, default='unpaid')
    # Scheduling
    is_scheduled = models.BooleanField(default=False)
    scheduled_time = models.DateTimeField(null=True, blank=True)
    # Timestamps
    accepted_at = models.DateTimeField(null=True, blank=True)
    picked_up_at = models.DateTimeField(null=True, blank=True)
    delivered_at = models.DateTimeField(null=True, blank=True)
    cancelled_at = models.DateTimeField(null=True, blank=True)
    cancellation_reason = models.TextField(blank=True)
    # Proof of delivery
    delivery_proof = models.ImageField(upload_to='delivery_proofs/', null=True, blank=True)
    delivery_notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'deliveries'
        ordering = ['-created_at']

    def __str__(self):
        return f'Delivery {self.id} - {self.status}'

    @property
    def estimated_distance_km(self):
        """Rough haversine distance estimate."""
        import math
        lat1, lon1 = math.radians(self.pickup_latitude), math.radians(self.pickup_longitude)
        lat2, lon2 = math.radians(self.dropoff_latitude), math.radians(self.dropoff_longitude)
        dlat = lat2 - lat1
        dlon = lon2 - lon1
        a = math.sin(dlat/2)**2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon/2)**2
        return round(6371 * 2 * math.asin(math.sqrt(a)), 2)


class DeliveryTracking(models.Model):
    """Logs each status change / location update."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    delivery = models.ForeignKey(Delivery, on_delete=models.CASCADE, related_name='tracking_history')
    status = models.CharField(max_length=20, choices=Delivery.STATUS_CHOICES)
    latitude = models.FloatField(null=True, blank=True)
    longitude = models.FloatField(null=True, blank=True)
    description = models.TextField(blank=True)
    updated_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    timestamp = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'delivery_tracking'
        ordering = ['timestamp']

    def __str__(self):
        return f'{self.delivery_id} — {self.status} @ {self.timestamp}'
