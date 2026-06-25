from django.urls import path
from . import views

urlpatterns = [
    # Rider / Customer
    path('', views.WalletView.as_view(), name='wallet'),
    path('withdraw/', views.WithdrawView.as_view(), name='wallet_withdraw'),
    path('transactions/', views.WalletTransactionListView.as_view(), name='wallet_transactions'),

    # Admin
    path('platform/', views.PlatformWalletView.as_view(), name='platform_wallet'),
    path('disburse/', views.DisburseToRiderView.as_view(), name='disburse_to_rider'),
    path('riders/', views.AllRiderWalletsView.as_view(), name='all_rider_wallets'),
    path('withdrawals/pending/', views.PendingWithdrawalsView.as_view(), name='pending_withdrawals'),
    path('withdrawals/<uuid:pk>/approve/', views.ApproveWithdrawalView.as_view(), name='approve_withdrawal'),
]
