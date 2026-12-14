import hashlib

from django.contrib.auth import authenticate
from django.utils.decorators import method_decorator
from django.views.decorators.cache import never_cache
from rest_framework import serializers, status, viewsets
from rest_framework.authtoken.models import Token
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import SimpleRateThrottle
from rest_framework.views import APIView

from .models import Producto
from .serializers import ProductoSerializer


class LoginThrottle(SimpleRateThrottle):
    """Limita los intentos de login por nombre de usuario (fuerza bruta).

    Se cuenta por usuario y no por IP, porque detrás del proxy de Render la IP
    del cliente no es un identificador fiable.
    """

    scope = "login"

    def get_cache_key(self, request, view):
        usuario = str(request.data.get("username", "")).strip().lower()[:150]
        ident = hashlib.sha256(usuario.encode("utf-8")).hexdigest()
        return self.cache_format % {"scope": self.scope, "ident": ident}


class LoginSerializer(serializers.Serializer):
    username = serializers.CharField(max_length=150)
    password = serializers.CharField(max_length=128, trim_whitespace=False)


@method_decorator(never_cache, name="dispatch")
class TokenLoginView(APIView):
    """POST /api/auth/token/ -> {"token": "..."} con credenciales válidas."""

    authentication_classes = []
    permission_classes = [AllowAny]
    throttle_classes = [LoginThrottle]

    def post(self, request):
        datos = LoginSerializer(data=request.data)
        datos.is_valid(raise_exception=True)
        usuario = authenticate(
            request=request,
            username=datos.validated_data["username"],
            password=datos.validated_data["password"],
        )
        if usuario is None:
            return Response({"detail": "Credenciales inválidas."}, status=status.HTTP_401_UNAUTHORIZED)
        token, _ = Token.objects.get_or_create(user=usuario)
        return Response({"token": token.key, "usuario": usuario.get_username(), "es_personal": usuario.is_staff})


@method_decorator(never_cache, name="dispatch")
class TokenLogoutView(APIView):
    """POST /api/auth/logout/ -> invalida el token del usuario autenticado."""

    permission_classes = [IsAuthenticated]

    def post(self, request):
        Token.objects.filter(user=request.user).delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


@method_decorator(never_cache, name="dispatch")
class ProductoViewSet(viewsets.ModelViewSet):
    """CRUD de productos.

    - Usuario normal: solo ve y modifica los productos que creó; uno ajeno responde 404.
    - Personal (is_staff): ve y administra todos.
    """

    serializer_class = ProductoSerializer
    queryset = Producto.objects.all().order_by("id")
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        queryset = super().get_queryset()
        usuario = self.request.user
        if usuario.is_staff:
            return queryset
        return queryset.filter(propietario=usuario)

    def perform_create(self, serializer):
        # El propietario lo decide el servidor con el token autenticado.
        serializer.save(propietario=self.request.user)
