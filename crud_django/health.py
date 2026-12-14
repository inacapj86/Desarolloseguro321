import logging

from django.conf import settings
from django.db import connection
from django.http import JsonResponse
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET

logger = logging.getLogger(__name__)


@never_cache
@require_GET
def healthz(request):
    """Comprobación de disponibilidad: base de datos y revisión publicada.

    No revela detalles internos: ante una falla responde solo status=error.
    """
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
            cursor.fetchone()
    except Exception:
        logger.exception("healthz: la base de datos no responde")
        return JsonResponse({"status": "error"}, status=503)
    return JsonResponse({"status": "ok", "revision": settings.APP_REVISION})
