from django.urls import path
from . import views

urlpatterns = [
    path('', views.PaymentListView.as_view(), name='payment_list'),
    path('initiate/', views.InitiatePaymentView.as_view(), name='initiate_payment'),
    path('verify/', views.VerifyPaymentView.as_view(), name='verify_payment'),
    path('<uuid:pk>/', views.PaymentDetailView.as_view(), name='payment_detail'),
]
