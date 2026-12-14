from decimal import Decimal

from rest_framework import serializers

from .models import Producto


class ProductoSerializer(serializers.ModelSerializer):
    """Validación en el servidor de los productos de la API.

    - Usuario normal: ve y envía nombre, descripcion, precio y stock.
    - Personal (is_staff): además ve y puede editar costo_interno y ve el propietario.
    El propietario y el id nunca se aceptan desde el cliente.
    """

    propietario = serializers.StringRelatedField(read_only=True)

    class Meta:
        model = Producto
        fields = ["id", "nombre", "descripcion", "precio", "stock", "costo_interno", "propietario"]
        read_only_fields = ["id"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        request = self.context.get("request")
        es_personal = bool(request and getattr(request.user, "is_staff", False))
        if not es_personal:
            # Minimización: estos campos no se muestran ni se aceptan.
            self.fields.pop("costo_interno", None)
            self.fields.pop("propietario", None)

    def validate_nombre(self, valor):
        valor = valor.strip()
        if not valor:
            raise serializers.ValidationError("El nombre no puede estar vacío.")
        return valor

    def validate_precio(self, valor):
        if valor < Decimal("0.01"):
            raise serializers.ValidationError("El precio debe ser al menos 0,01.")
        return valor

    def validate_stock(self, valor):
        if not 0 <= valor <= 10000:
            raise serializers.ValidationError("El stock debe estar entre 0 y 10000.")
        return valor

    def validate_costo_interno(self, valor):
        if valor < 0:
            raise serializers.ValidationError("El costo no puede ser negativo.")
        return valor
