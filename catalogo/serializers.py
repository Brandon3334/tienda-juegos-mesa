from collections.abc import Mapping

from rest_framework import serializers

from .forms import PedidoForm
from .models import Categoria, Juego, Pedido


MAX_FILTER_INTEGER = 2147483647


class CategoriaSerializer(serializers.ModelSerializer):
    class Meta:
        model = Categoria
        fields = ("id", "nombre")


class JuegoQuerySerializer(serializers.Serializer):
    categoria = serializers.IntegerField(
        required=False,
        min_value=1,
        max_value=MAX_FILTER_INTEGER,
    )
    search = serializers.CharField(
        required=False,
        allow_blank=False,
        max_length=150,
    )
    disponible = serializers.BooleanField(required=False)
    precio_min = serializers.IntegerField(
        required=False,
        min_value=0,
        max_value=MAX_FILTER_INTEGER,
    )
    precio_max = serializers.IntegerField(
        required=False,
        min_value=0,
        max_value=MAX_FILTER_INTEGER,
    )

    def validate(self, attrs):
        unknown_parameters = set(self.initial_data.keys()).difference(self.fields)
        if unknown_parameters:
            names = ", ".join(sorted(unknown_parameters))
            raise serializers.ValidationError({
                "query": f"Parámetros no admitidos: {names}."
            })

        category_id = attrs.get("categoria")
        if category_id is not None and not Categoria.objects.filter(
            pk=category_id
        ).exists():
            raise serializers.ValidationError({
                "categoria": "La categoría indicada no existe."
            })

        min_price = attrs.get("precio_min")
        max_price = attrs.get("precio_max")
        if (
            min_price is not None
            and max_price is not None
            and min_price > max_price
        ):
            raise serializers.ValidationError({
                "precio_min": "No puede ser mayor que precio_max."
            })

        return attrs


class JuegoSerializer(serializers.ModelSerializer):
    categoria = CategoriaSerializer(read_only=True)
    imagen = serializers.ImageField(read_only=True)

    class Meta:
        model = Juego
        fields = (
            "id",
            "nombre",
            "descripcion",
            "precio",
            "categoria",
            "disponible",
            "stock",
            "imagen",
        )


class PedidoCreateSerializer(serializers.Serializer):
    juego = serializers.PrimaryKeyRelatedField(queryset=Juego.objects.all())

    def to_internal_value(self, data):
        if isinstance(data, Mapping):
            allowed_fields = {"juego"}.union(PedidoForm.base_fields)
            unknown_fields = set(data.keys()).difference(allowed_fields)
            if unknown_fields:
                raise serializers.ValidationError({
                    field: "Este campo no está permitido."
                    for field in sorted(unknown_fields)
                })

        return super().to_internal_value(data)

    def validate(self, attrs):
        formulario = PedidoForm(data=self.initial_data)
        if not formulario.is_valid():
            raise serializers.ValidationError(formulario.errors)

        attrs["datos_pedido"] = formulario.cleaned_data
        return attrs


class PedidoJuegoSerializer(serializers.ModelSerializer):
    class Meta:
        model = Juego
        fields = ("id", "nombre")


class PedidoSerializer(serializers.ModelSerializer):
    juego = PedidoJuegoSerializer(read_only=True)
    total = serializers.IntegerField(read_only=True)

    class Meta:
        model = Pedido
        fields = (
            "id",
            "codigo",
            "juego",
            "nombre_cliente",
            "correo",
            "telefono",
            "cantidad",
            "fecha_hora",
            "total",
        )
