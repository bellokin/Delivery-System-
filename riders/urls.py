from django.urls import path
from . import views

urlpatterns = [
    path('register/', views.RiderRegisterView.as_view(), name='rider_register'),
    path('profile/', views.RiderProfileView.as_view(), name='rider_profile'),
    path('location/', views.RiderLocationUpdateView.as_view(), name='rider_location'),
    # Admin endpoints under /api/admin/riders/...
    path('riders/', views.AllRidersView.as_view(), name='admin_all_riders'),
    path('riders/pending/', views.PendingRidersView.as_view(), name='admin_pending_riders'),
    path('riders/<uuid:pk>/approve/', views.ApproveRiderView.as_view(), name='admin_approve_rider'),
    path('riders/<uuid:pk>/reject/', views.RejectRiderView.as_view(), name='admin_reject_rider'),
]
