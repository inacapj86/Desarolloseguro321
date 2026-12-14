from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static

from .health import healthz


urlpatterns = [

    path('admin/', admin.site.urls),

    path('healthz/', healthz, name='healthz'),

    path('api/', include('productos.api_urls')),

    path('', include('productos.urls')),

    path('', include('django.contrib.auth.urls')),

]


if settings.DEBUG:

    urlpatterns += static(
        settings.MEDIA_URL,
        document_root=settings.MEDIA_ROOT
    )

    urlpatterns += static(
        settings.STATIC_URL,
        document_root=settings.STATIC_ROOT
    )