from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Q
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render

from .forms import PedidoForm, RegistroUsuarioForm
from .models import Categoria, Juego, Pedido
from .services import (
    JuegoNoDisponible,
    StockInsuficiente,
    crear_pedido as crear_pedido_transaccional,
)


def registro_usuario(request):
    if request.method == "POST":
        formulario = RegistroUsuarioForm(request.POST)
        if formulario.is_valid():
            usuario = formulario.save()
            messages.success(
                request,
                "Tu cuenta se creó correctamente. Ya puedes iniciar sesión.",
            )
            return redirect("catalogo:iniciar_sesion")
    else:
        formulario = RegistroUsuarioForm()

    return render(
        request,
        "catalogo/registro.html",
        {"formulario": formulario},
    )


def catalogo(request):
    consulta = request.GET.get("q", "").strip()
    categoria_seleccionada = request.GET.get("categoria", "").strip()

    juegos = Juego.objects.filter(disponible=True).select_related("categoria")
    if consulta:
        juegos = juegos.filter(
            Q(nombre__icontains=consulta) | Q(descripcion__icontains=consulta)
        )

    try:
        categoria_id = int(categoria_seleccionada)
    except (TypeError, ValueError):
        categoria_id = None

    if categoria_id is not None:
        juegos = juegos.filter(categoria_id=categoria_id)

    contexto = {
        "juegos": juegos.order_by("nombre"),
        "categorias": Categoria.objects.order_by("nombre"),
        "consulta": consulta,
        "categoria_seleccionada": categoria_seleccionada,
    }
    return render(request, "catalogo/catalogo.html", contexto)


def detalle_juego(request, juego_id):
    juego = get_object_or_404(
        Juego.objects.filter(disponible=True).select_related("categoria"),
        id=juego_id,
    )
    return render(request, "catalogo/detalle_juego.html", {"juego": juego})


@login_required
def crear_pedido(request, juego_id):
    juego = get_object_or_404(
        Juego.objects.filter(disponible=True, stock__gt=0).select_related("categoria"),
        id=juego_id,
    )

    if request.method == "POST":
        formulario = PedidoForm(request.POST)
        if formulario.is_valid():
            try:
                pedido = crear_pedido_transaccional(
                    usuario=request.user,
                    juego_id=juego_id,
                    datos_pedido=formulario.cleaned_data,
                )
            except StockInsuficiente:
                formulario.add_error(
                    "cantidad",
                    "No hay suficiente stock para la cantidad solicitada.",
                )
            except JuegoNoDisponible as error:
                raise Http404("El juego ya no está disponible.") from error
            else:
                return redirect(
                    "catalogo:comprobante_pedido", codigo=pedido.codigo
                )
    else:
        formulario = PedidoForm()

    return render(
        request,
        "catalogo/crear_pedido.html",
        {"formulario": formulario, "juego": juego},
    )


@login_required
def mis_pedidos(request):
    pedidos = Pedido.objects.filter(usuario=request.user).select_related("juego")
    return render(request, "catalogo/mis_pedidos.html", {"pedidos": pedidos})


@login_required
def comprobante_pedido(request, codigo):
    pedidos = Pedido.objects.select_related("juego", "juego__categoria")
    if request.user.is_staff and request.user.has_perm("catalogo.view_pedido"):
        pedidos = pedidos.filter(Q(usuario=request.user) | Q(usuario__isnull=True))
    else:
        pedidos = pedidos.filter(usuario=request.user)

    pedido = get_object_or_404(pedidos, codigo=codigo)
    return render(
        request,
        "catalogo/comprobante_pedido.html",
        {"pedido": pedido, "total": pedido.total},
    )
