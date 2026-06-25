from django.urls import path
from . import views

urlpatterns = [
    path('', views.DeliveryListCreateView.as_view(), name='delivery_list_create'),
    path('available/', views.AvailableDeliveriesView.as_view(), name='available_deliveries'),
    path('<uuid:pk>/', views.DeliveryDetailView.as_view(), name='delivery_detail'),
    path('<uuid:pk>/status/', views.UpdateDeliveryStatusView.as_view(), name='update_delivery_status'),
    path('<uuid:pk>/tracking/', views.DeliveryTrackingView.as_view(), name='delivery_tracking'),
    path('<uuid:pk>/location/', views.LocationUpdateView.as_view(), name='delivery_location_update'),
    path('<uuid:pk>/proof/', views.UploadDeliveryProofView.as_view(), name='upload_delivery_proof'),
]
