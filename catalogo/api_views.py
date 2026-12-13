from rest_framework.permissions import AllowAny
from rest_framework.renderers import JSONRenderer
from rest_framework.viewsets import ReadOnlyModelViewSet

from .models import Categoria, Juego
from .serializers import CategoriaSerializer, JuegoSerializer


class PublicReadOnlyViewSet(ReadOnlyModelViewSet):
    permission_classes = (AllowAny,)
    renderer_classes = (JSONRenderer,)


class CategoriaViewSet(PublicReadOnlyViewSet):
    queryset = Categoria.objects.all()
    serializer_class = CategoriaSerializer


class JuegoViewSet(PublicReadOnlyViewSet):
    queryset = Juego.objects.select_related("categoria").all()
    serializer_class = JuegoSerializer
