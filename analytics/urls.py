from django.urls import path
from . import views

urlpatterns = [
    path('admin/', views.AdminDashboardView.as_view(), name='admin_dashboard'),
    path('rider/', views.RiderDashboardView.as_view(), name='rider_dashboard'),
]
