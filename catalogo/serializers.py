from rest_framework import serializers

from .models import Categoria, Juego


class CategoriaSerializer(serializers.ModelSerializer):
    class Meta:
        model = Categoria
        fields = ("id", "nombre")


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
