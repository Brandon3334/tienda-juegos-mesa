from django.contrib.auth.views import LoginView, LogoutView
from django.urls import path

from . import views


app_name = "catalogo"

urlpatterns = [
    path("", views.catalogo, name="catalogo"),
    path("accounts/registro/", views.registro_usuario, name="registro_usuario"),
    path(
        "accounts/login/",
        LoginView.as_view(
            template_name="catalogo/iniciar_sesion.html",
            next_page="catalogo:catalogo",
        ),
        name="iniciar_sesion",
    ),
    path(
        "accounts/logout/",
        LogoutView.as_view(next_page="catalogo:catalogo"),
        name="cerrar_sesion",
    ),
    path("mis-pedidos/", views.mis_pedidos, name="mis_pedidos"),
    path("juego/<int:juego_id>/", views.detalle_juego, name="detalle_juego"),
    path("juego/<int:juego_id>/pedido/", views.crear_pedido, name="crear_pedido"),
    path(
        "pedido/<str:codigo>/comprobante/",
        views.comprobante_pedido,
        name="comprobante_pedido",
    ),
]
