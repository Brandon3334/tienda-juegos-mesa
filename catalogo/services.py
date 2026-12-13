import secrets

from django.db import transaction
from django.db.models import F

from .models import Juego, Pedido


class JuegoNoDisponible(Exception):
    pass


class StockInsuficiente(Exception):
    pass


def _generar_codigo_pedido():
    caracteres = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
    while True:
        codigo = "PED-" + "".join(secrets.choice(caracteres) for _ in range(8))
        if not Pedido.objects.filter(codigo=codigo).exists():
            return codigo


@transaction.atomic
def crear_pedido(usuario, juego_id, datos_pedido):
    cantidad = datos_pedido["cantidad"]
    stock_actualizado = Juego.objects.filter(
        pk=juego_id,
        disponible=True,
        stock__gte=cantidad,
    ).update(stock=F("stock") - cantidad)

    if not stock_actualizado:
        juego = Juego.objects.filter(pk=juego_id).only("disponible").first()
        if juego is None or not juego.disponible:
            raise JuegoNoDisponible
        raise StockInsuficiente

    juego = Juego.objects.select_related("categoria").get(pk=juego_id)
    return Pedido.objects.create(
        usuario=usuario,
        juego=juego,
        codigo=_generar_codigo_pedido(),
        **datos_pedido,
    )
