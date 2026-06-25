from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from drf_spectacular.views import SpectacularAPIView, SpectacularRedocView, SpectacularSwaggerView

urlpatterns = [
    path('admin/', admin.site.urls),

    # Auth
    path('api/auth/', include('authentication.urls')),

    # Core
    path('api/deliveries/', include('deliveries.urls')),
    path('api/riders/', include('riders.urls')),
    path('api/payments/', include('payments.urls')),
    path('api/addresses/', include('addresses.urls')),
    path('api/reviews/', include('reviews.urls')),
    path('api/wallet/', include('wallet.urls')),
    path('api/notifications/', include('notifications.urls')),
    path('api/analytics/', include('analytics.urls')),

    # Admin rider management (reuse riders.urls admin patterns)
    path('api/admin/', include('riders.urls')),

    # API Docs
    path('api/schema/', SpectacularAPIView.as_view(), name='schema'),
    path('api/docs/', SpectacularSwaggerView.as_view(url_name='schema'), name='swagger-ui'),
    path('api/redoc/', SpectacularRedocView.as_view(url_name='schema'), name='redoc'),
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
