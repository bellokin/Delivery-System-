from django.db import models
from authentication.models import User
from riders.models import RiderProfile
from deliveries.models import Delivery
import uuid


class Review(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    delivery = models.OneToOneField(Delivery, on_delete=models.CASCADE, related_name='review')
    customer = models.ForeignKey(User, on_delete=models.CASCADE, related_name='reviews_given')
    rider = models.ForeignKey(RiderProfile, on_delete=models.CASCADE, related_name='reviews')
    rating = models.PositiveSmallIntegerField()  # 1-5
    comment = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'reviews'
        ordering = ['-created_at']

    def __str__(self):
        return f'Review {self.rating}★ for {self.rider.user.full_name}'

    def save(self, *args, **kwargs):
        if not 1 <= self.rating <= 5:
            raise ValueError('Rating must be between 1 and 5.')
        super().save(*args, **kwargs)
        # Update rider's average rating
        from django.db.models import Avg
        avg = Review.objects.filter(rider=self.rider).aggregate(Avg('rating'))['rating__avg']
        self.rider.average_rating = round(avg, 2)
        self.rider.save(update_fields=['average_rating'])
