from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import path, include
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView, SpectacularRedocView
from rest_framework_simplejwt.views import (
    TokenBlacklistView,
    TokenObtainPairView,
    TokenRefreshView,
    TokenVerifyView,
)
urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include('Authentication.urls')),
    path('token/', TokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    path('token/verify/', TokenVerifyView.as_view(), name='token_verify'),
    # Logout: blacklists the refresh token
    path('token/blacklist/', TokenBlacklistView.as_view(), name='token_blacklist'),
    # Schema + Docs
    # Schema JSON
    path("schema/", SpectacularAPIView.as_view(), name="schema"),
    # Swagger UI
    path("swagger/", SpectacularSwaggerView.as_view(url_name="schema"), name="swagger-ui"),
    # ReDoc
    path("redoc/", SpectacularRedocView.as_view(url_name="schema"), name="redoc"),
    path("", include('companies.urls')),
    path("", include('workflows.urls')),
    path("", include('files.urls')),
    path("", include('jobs.urls')),
    path("", include('interviews.urls')),
    path("", include('scorecards.urls')),
    path("", include('notifications.urls')),
    path("", include('reports.urls')),
]

# Public uploads (logos, profile images, company documents) in development only.
urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
