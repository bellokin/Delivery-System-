from django.db import models
from authentication.models import User
import uuid


class Notification(models.Model):
    TYPE_CHOICES = (
        ('delivery', 'Delivery'),
        ('payment', 'Payment'),
        ('system', 'System'),
        ('rider', 'Rider'),
    )

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='notifications')
    title = models.CharField(max_length=200)
    message = models.TextField()
    notification_type = models.CharField(max_length=20, choices=TYPE_CHOICES, default='system')
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'notifications'
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.user.email} — {self.title}'
