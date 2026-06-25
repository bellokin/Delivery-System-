from django.db import models
from authentication.models import User
from deliveries.models import Delivery
import uuid


class Payment(models.Model):
    STATUS_CHOICES = (
        ('pending', 'Pending'),
        ('success', 'Success'),
        ('failed', 'Failed'),
        ('refunded', 'Refunded'),
    )
    METHOD_CHOICES = (
        ('paystack', 'Paystack'),
        ('cash', 'Cash'),
        ('wallet', 'Wallet'),
    )

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='payments')
    delivery = models.OneToOneField(Delivery, on_delete=models.CASCADE, related_name='payment')
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    method = models.CharField(max_length=20, choices=METHOD_CHOICES, default='paystack')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    # Paystack fields
    paystack_reference = models.CharField(max_length=200, unique=True, null=True, blank=True)
    paystack_access_code = models.CharField(max_length=200, null=True, blank=True)
    paystack_authorization_url = models.URLField(null=True, blank=True)
    paystack_response = models.JSONField(null=True, blank=True)
    paid_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'payments'
        ordering = ['-created_at']

    def __str__(self):
        return f'Payment {self.id} — {self.status}'
