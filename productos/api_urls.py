from django.urls import path
from rest_framework.routers import SimpleRouter

from .api_views import ProductoViewSet, TokenLoginView, TokenLogoutView

router = SimpleRouter()
router.register("productos", ProductoViewSet, basename="api-producto")

urlpatterns = [
    path("auth/token/", TokenLoginView.as_view(), name="api-token"),
    path("auth/logout/", TokenLogoutView.as_view(), name="api-logout"),
] + router.urls
