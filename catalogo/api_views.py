from rest_framework.permissions import AllowAny
from rest_framework.renderers import JSONRenderer
from rest_framework.viewsets import ReadOnlyModelViewSet

from .models import Categoria, Juego
from .serializers import (
    CategoriaSerializer,
    JuegoQuerySerializer,
    JuegoSerializer,
)


class PublicReadOnlyViewSet(ReadOnlyModelViewSet):
    permission_classes = (AllowAny,)
    renderer_classes = (JSONRenderer,)


class CategoriaViewSet(PublicReadOnlyViewSet):
    queryset = Categoria.objects.all()
    serializer_class = CategoriaSerializer


class JuegoViewSet(PublicReadOnlyViewSet):
    queryset = Juego.objects.select_related("categoria").all()
    serializer_class = JuegoSerializer

    def get_queryset(self):
        queryset = super().get_queryset()
        query_params = self.request.query_params.copy()
        query_params.pop("format", None)
        query = JuegoQuerySerializer(data=query_params.dict())
        query.is_valid(raise_exception=True)
        filters = query.validated_data

        if "categoria" in filters:
            queryset = queryset.filter(categoria_id=filters["categoria"])
        if "search" in filters:
            queryset = queryset.filter(nombre__icontains=filters["search"])
        if "disponible" in filters:
            queryset = queryset.filter(disponible=filters["disponible"])
        if "precio_min" in filters:
            queryset = queryset.filter(precio__gte=filters["precio_min"])
        if "precio_max" in filters:
            queryset = queryset.filter(precio__lte=filters["precio_max"])

        return queryset
