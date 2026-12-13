from rest_framework import mixins, status, viewsets
from rest_framework.exceptions import NotFound, ValidationError
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.renderers import JSONRenderer
from rest_framework.response import Response
from rest_framework.viewsets import ReadOnlyModelViewSet
from rest_framework_simplejwt.authentication import JWTAuthentication

from .models import Categoria, Juego, Pedido
from .serializers import (
    CategoriaSerializer,
    JuegoQuerySerializer,
    JuegoSerializer,
    PedidoCreateSerializer,
    PedidoSerializer,
)
from .services import JuegoNoDisponible, StockInsuficiente, crear_pedido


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


class PedidoViewSet(
    mixins.ListModelMixin,
    mixins.CreateModelMixin,
    mixins.RetrieveModelMixin,
    viewsets.GenericViewSet,
):
    authentication_classes = (JWTAuthentication,)
    permission_classes = (IsAuthenticated,)
    http_method_names = ("get", "post", "head", "options")
    queryset = Pedido.objects.select_related("juego").all()
    serializer_class = PedidoSerializer

    def get_queryset(self):
        return super().get_queryset().filter(usuario=self.request.user)

    def get_serializer_class(self):
        if self.action == "create":
            return PedidoCreateSerializer
        return PedidoSerializer

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            pedido = crear_pedido(
                usuario=request.user,
                juego_id=serializer.validated_data["juego"].pk,
                datos_pedido=serializer.validated_data["datos_pedido"],
            )
        except JuegoNoDisponible as error:
            raise NotFound("El juego no está disponible.") from error
        except StockInsuficiente as error:
            raise ValidationError({
                "cantidad": "No hay suficiente stock para la cantidad solicitada."
            }) from error

        respuesta = PedidoSerializer(
            pedido,
            context=self.get_serializer_context(),
        )
        return Response(respuesta.data, status=status.HTTP_201_CREATED)
