from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView
from . import views

urlpatterns = [
    path('register/', views.RegisterView.as_view(), name='register'),
    path('login/', views.LoginView.as_view(), name='login'),
    path('logout/', views.LogoutView.as_view(), name='logout'),
    path('refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    path('profile/', views.ProfileView.as_view(), name='profile'),
    path('reset-password/', views.PasswordResetRequestView.as_view(), name='password_reset_request'),
    path('reset-password/confirm/', views.PasswordResetConfirmView.as_view(), name='password_reset_confirm'),
]
