from django.urls import path
from . import views

urlpatterns = [
    path('', views.SavedAddressListCreateView.as_view(), name='address_list_create'),
    path('<uuid:pk>/', views.SavedAddressDetailView.as_view(), name='address_detail'),
]
