from rest_framework.routers import DefaultRouter

from .api_views import CategoriaViewSet, JuegoViewSet


router = DefaultRouter()
router.register("categorias", CategoriaViewSet, basename="api-categoria")
router.register("juegos", JuegoViewSet, basename="api-juego")

urlpatterns = router.urls
