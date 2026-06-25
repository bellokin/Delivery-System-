from django.contrib import admin
from .models import Review


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ['customer', 'rider', 'rating', 'created_at']
    list_filter = ['rating']
