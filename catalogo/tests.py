from datetime import timedelta
from unittest.mock import patch

from django.contrib.auth.models import Group, Permission, User
from django.db import IntegrityError
from django.test import Client, TestCase
from django.urls import reverse
from django.utils import timezone
from rest_framework.request import Request
from rest_framework.test import APIClient, APIRequestFactory, APITestCase
from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework_simplejwt.tokens import AccessToken

from .forms import PedidoForm
from .models import Categoria, Juego, Pedido


class RegistroUsuarioTests(TestCase):
    def datos_registro(self, **cambios):
        datos = {
            "username": "nuevo_jugador",
            "email": "nuevo@example.com",
            "password1": "G4!T7r#vQ2zP9@kL5mN8",
            "password2": "G4!T7r#vQ2zP9@kL5mN8",
        }
        datos.update(cambios)
        return datos

    def test_registro_correcto_guarda_hash_muestra_mensaje_y_redirige(self):
        respuesta = self.client.post(
            reverse("catalogo:registro_usuario"),
            self.datos_registro(),
            follow=True,
        )

        usuario = User.objects.get(username="nuevo_jugador")
        self.assertEqual(
            respuesta.redirect_chain,
            [(reverse("catalogo:iniciar_sesion"), 302)],
        )
        self.assertContains(respuesta, "Tu cuenta se creó correctamente")
        self.assertEqual(usuario.email, "nuevo@example.com")
        self.assertNotEqual(usuario.password, "G4!T7r#vQ2zP9@kL5mN8")
        self.assertTrue(usuario.check_password("G4!T7r#vQ2zP9@kL5mN8"))
        self.assertFalse(usuario.is_staff)
        self.assertFalse(usuario.is_superuser)

    def test_registro_rechaza_correo_duplicado_sin_distinguir_mayusculas(self):
        User.objects.create_user(
            username="usuario_existente",
            email="existente@example.com",
            password="UnaClaveSegura!123",
        )

        respuesta = self.client.post(
            reverse("catalogo:registro_usuario"),
            self.datos_registro(email="EXISTENTE@example.com"),
        )

        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, "Ya existe una cuenta registrada")
        self.assertEqual(User.objects.count(), 1)

    def test_registro_rechaza_nombre_de_usuario_duplicado(self):
        User.objects.create_user(
            username="nuevo_jugador",
            email="otro@example.com",
            password="UnaClaveSegura!123",
        )

        respuesta = self.client.post(
            reverse("catalogo:registro_usuario"),
            self.datos_registro(email="distinto@example.com"),
        )

        self.assertEqual(respuesta.status_code, 200)
        self.assertTrue(
            respuesta.context["formulario"].has_error("username", "unique")
        )
        self.assertEqual(User.objects.count(), 1)

    def test_registro_rechaza_contrasenas_diferentes(self):
        respuesta = self.client.post(
            reverse("catalogo:registro_usuario"),
            self.datos_registro(password2="OtraClaveSegura!456"),
        )

        self.assertEqual(respuesta.status_code, 200)
        self.assertTrue(
            respuesta.context["formulario"].has_error(
                "password2", "password_mismatch"
            )
        )
        self.assertEqual(User.objects.count(), 0)

    def test_registro_rechaza_contrasena_que_no_cumple_validadores_django(self):
        respuesta = self.client.post(
            reverse("catalogo:registro_usuario"),
            self.datos_registro(password1="123", password2="123"),
        )

        self.assertEqual(respuesta.status_code, 200)
        self.assertTrue(
            respuesta.context["formulario"].has_error(
                "password2", "password_too_short"
            )
        )
        self.assertEqual(User.objects.count(), 0)

    def test_navegacion_enlaza_registro_y_inicio_de_sesion(self):
        respuesta = self.client.get(reverse("catalogo:catalogo"))

        self.assertContains(
            respuesta,
            f'href="{reverse("catalogo:registro_usuario")}"',
        )
        self.assertContains(
            respuesta,
            f'href="{reverse("catalogo:iniciar_sesion")}"',
        )
        self.assertContains(
            respuesta,
            f'href="{reverse("catalogo:registro_usuario")}"',
        )
        self.assertNotContains(respuesta, reverse("catalogo:cerrar_sesion"))

    def test_inicio_de_sesion_autentica_y_redirige_al_catalogo(self):
        password = "G4!T7r#vQ2zP9@kL5mN8"
        usuario = User.objects.create_user(
            username="jugador_registrado",
            email="jugador@example.com",
            password=password,
        )

        respuesta = self.client.post(
            reverse("catalogo:iniciar_sesion"),
            {"username": "jugador_registrado", "password": password},
        )

        self.assertRedirects(respuesta, reverse("catalogo:catalogo"))
        self.assertEqual(self.client.session["_auth_user_id"], str(usuario.pk))

    def test_inicio_de_sesion_rechaza_contrasena_incorrecta(self):
        User.objects.create_user(
            username="usuario_login",
            email="login@example.com",
            password="G4!T7r#vQ2zP9@kL5mN8",
        )

        respuesta = self.client.post(
            reverse("catalogo:iniciar_sesion"),
            {"username": "usuario_login", "password": "ContrasenaIncorrecta!"},
        )

        self.assertEqual(respuesta.status_code, 200)
        self.assertTrue(respuesta.context["form"].non_field_errors())
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_navegacion_autenticada_muestra_usuario_y_cierre_de_sesion(self):
        usuario = User.objects.create_user(
            username="usuario_autenticado",
            email="autenticado@example.com",
            password="G4!T7r#vQ2zP9@kL5mN8",
        )
        self.client.force_login(usuario)

        respuesta = self.client.get(reverse("catalogo:catalogo"))

        self.assertContains(respuesta, "usuario_autenticado")
        self.assertContains(
            respuesta,
            f'action="{reverse("catalogo:cerrar_sesion")}"',
        )
        self.assertContains(respuesta, 'method="post"')
        self.assertContains(respuesta, 'name="csrfmiddlewaretoken"')
        self.assertNotContains(respuesta, reverse("catalogo:iniciar_sesion"))
        self.assertNotContains(respuesta, reverse("catalogo:registro_usuario"))

    def test_cierre_de_sesion_post_finaliza_sesion_y_redirige(self):
        usuario = User.objects.create_user(
            username="usuario_cerrar",
            email="cerrar@example.com",
            password="G4!T7r#vQ2zP9@kL5mN8",
        )
        self.client.force_login(usuario)

        respuesta = self.client.post(reverse("catalogo:cerrar_sesion"))

        self.assertRedirects(respuesta, reverse("catalogo:catalogo"))
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_cierre_de_sesion_rechaza_get_y_conserva_sesion(self):
        usuario = User.objects.create_user(
            username="usuario_get_logout",
            email="getlogout@example.com",
            password="G4!T7r#vQ2zP9@kL5mN8",
        )
        self.client.force_login(usuario)

        respuesta = self.client.get(reverse("catalogo:cerrar_sesion"))

        self.assertEqual(respuesta.status_code, 405)
        self.assertEqual(
            self.client.session["_auth_user_id"],
            str(usuario.pk),
        )

    def test_cierre_de_sesion_requiere_csrf(self):
        usuario = User.objects.create_user(
            username="usuario_csrf_logout",
            email="csrflogout@example.com",
            password="G4!T7r#vQ2zP9@kL5mN8",
        )
        cliente = Client(enforce_csrf_checks=True)
        cliente.force_login(usuario)

        sin_token = cliente.post(reverse("catalogo:cerrar_sesion"))

        self.assertEqual(sin_token.status_code, 403)
        self.assertEqual(
            cliente.session["_auth_user_id"],
            str(usuario.pk),
        )

        cliente.get(reverse("catalogo:iniciar_sesion"))
        token = cliente.cookies["csrftoken"].value
        con_token = cliente.post(
            reverse("catalogo:cerrar_sesion"),
            HTTP_X_CSRFTOKEN=token,
        )

        self.assertRedirects(con_token, reverse("catalogo:catalogo"))
        self.assertNotIn("_auth_user_id", cliente.session)

    def test_catalogo_publico_se_accede_despues_del_cierre(self):
        usuario = User.objects.create_user(
            username="usuario_catalogo",
            email="catalogo@example.com",
            password="G4!T7r#vQ2zP9@kL5mN8",
        )
        self.client.force_login(usuario)

        self.client.post(reverse("catalogo:cerrar_sesion"))
        respuesta = self.client.get(reverse("catalogo:catalogo"))

        self.assertEqual(respuesta.status_code, 200)
        self.assertNotIn("_auth_user_id", self.client.session)
        self.assertContains(
            respuesta,
            f'href="{reverse("catalogo:iniciar_sesion")}"',
        )


class PedidoFlowTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.categoria = Categoria.objects.create(nombre="Pruebas")
        cls.usuario = User.objects.create_user(
            username="comprador_pruebas",
            password="G4!T7r#vQ2zP9@kL5mN8",
        )
        cls.otro_usuario = User.objects.create_user(
            username="otro_comprador",
            password="G4!T7r#vQ2zP9@kL5mN8",
        )
        cls.juego = Juego.objects.create(
            categoria=cls.categoria,
            nombre="Juego de prueba",
            descripcion="Descripción de prueba.",
            imagen="juegos/prueba.png",
            precio=10000,
            cantidad_jugadores=4,
            edad_minima=8,
            stock=3,
            disponible=True,
        )
        cls.juego_agotado = Juego.objects.create(
            categoria=cls.categoria,
            nombre="Juego agotado",
            descripcion="Sin stock.",
            imagen="juegos/agotado.png",
            precio=8000,
            cantidad_jugadores=2,
            edad_minima=6,
            stock=0,
            disponible=True,
        )
        cls.juego_no_disponible = Juego.objects.create(
            categoria=cls.categoria,
            nombre="Juego no disponible",
            descripcion="No visible.",
            imagen="juegos/no-disponible.png",
            precio=9000,
            cantidad_jugadores=2,
            edad_minima=6,
            stock=2,
            disponible=False,
        )

    def setUp(self):
        self.client.force_login(self.usuario)

    def datos_formulario(self, cantidad=1):
        return {
            "nombre_cliente": "Ana Pérez",
            "correo": "ANA@EJEMPLO.COM",
            "telefono": "+56 9 1234 5678",
            "cantidad": cantidad,
        }

    def crear_pedido(self, usuario, codigo, cantidad=1):
        return Pedido.objects.create(
            usuario=usuario,
            juego=self.juego,
            nombre_cliente="Cliente de prueba",
            correo="cliente@example.com",
            telefono="+56 9 1234 5678",
            cantidad=cantidad,
            codigo=codigo,
        )

    def test_formulario_acepta_datos_validos_y_normaliza(self):
        formulario = PedidoForm(data=self.datos_formulario())
        self.assertTrue(formulario.is_valid())
        self.assertEqual(formulario.cleaned_data["correo"], "ana@ejemplo.com")

    def test_formulario_solo_expone_campos_del_cliente(self):
        self.assertEqual(
            list(PedidoForm().fields),
            ["nombre_cliente", "correo", "telefono", "cantidad"],
        )

    def test_formulario_rechaza_cantidad_cero(self):
        self.assertFalse(PedidoForm(data=self.datos_formulario(0)).is_valid())

    def test_formulario_rechaza_cantidad_seis(self):
        self.assertFalse(PedidoForm(data=self.datos_formulario(6)).is_valid())

    def test_formulario_rechaza_correo_invalido(self):
        datos = self.datos_formulario()
        datos["correo"] = "correo-invalido"
        self.assertFalse(PedidoForm(data=datos).is_valid())

    def test_formulario_rechaza_telefono_con_letras(self):
        datos = self.datos_formulario()
        datos["telefono"] = "5691234ABC"
        self.assertFalse(PedidoForm(data=datos).is_valid())

    def test_get_formulario_para_juego_disponible(self):
        respuesta = self.client.get(
            reverse("catalogo:crear_pedido", args=[self.juego.id])
        )
        self.assertEqual(respuesta.status_code, 200)

    def test_visitante_no_puede_crear_pedido(self):
        cliente_anonimo = Client()
        url_pedido = reverse("catalogo:crear_pedido", args=[self.juego.id])

        respuesta_get = cliente_anonimo.get(url_pedido)
        respuesta_post = cliente_anonimo.post(
            url_pedido,
            self.datos_formulario(),
        )

        self.assertEqual(respuesta_get.status_code, 302)
        self.assertEqual(
            respuesta_get.url,
            f"{reverse('catalogo:iniciar_sesion')}?next={url_pedido}",
        )
        self.assertEqual(respuesta_post.status_code, 302)
        self.assertEqual(Pedido.objects.count(), 0)
        self.assertEqual(Juego.objects.get(id=self.juego.id).stock, 3)

    def test_juego_agotado_devuelve_404(self):
        respuesta = self.client.get(
            reverse("catalogo:crear_pedido", args=[self.juego_agotado.id])
        )
        self.assertEqual(respuesta.status_code, 404)

    def test_juego_no_disponible_devuelve_404(self):
        respuesta = self.client.get(
            reverse("catalogo:crear_pedido", args=[self.juego_no_disponible.id])
        )
        self.assertEqual(respuesta.status_code, 404)

    def test_pedido_valido_crea_pedido_descuenta_stock_y_redirige(self):
        respuesta = self.client.post(
            reverse("catalogo:crear_pedido", args=[self.juego.id]),
            self.datos_formulario(2),
        )
        pedido = Pedido.objects.get()
        self.assertEqual(respuesta.status_code, 302)
        self.assertEqual(respuesta.url, reverse(
            "catalogo:comprobante_pedido", args=[pedido.codigo]
        ))
        self.assertEqual(Pedido.objects.count(), 1)
        self.assertEqual(Juego.objects.get(id=self.juego.id).stock, 1)
        self.assertEqual(pedido.usuario, self.usuario)
        self.assertTrue(pedido.codigo.startswith("PED-"))
        self.assertLessEqual(len(pedido.codigo), 12)

    def test_pedido_no_permite_manipular_usuario_propietario(self):
        datos = self.datos_formulario()
        datos["usuario"] = self.otro_usuario.pk

        respuesta = self.client.post(
            reverse("catalogo:crear_pedido", args=[self.juego.id]),
            datos,
        )

        pedido = Pedido.objects.get()
        self.assertEqual(respuesta.status_code, 302)
        self.assertEqual(pedido.usuario, self.usuario)
        self.assertNotEqual(pedido.usuario, self.otro_usuario)

    def test_mis_pedidos_muestra_solo_los_del_usuario_y_su_total(self):
        propio = self.crear_pedido(self.usuario, "PED-MIO00001", cantidad=2)
        ajeno = self.crear_pedido(self.otro_usuario, "PED-OTRO0001")

        respuesta = self.client.get(reverse("catalogo:mis_pedidos"))

        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, propio.codigo)
        self.assertContains(respuesta, "Juego de prueba")
        self.assertContains(respuesta, "2")
        self.assertContains(
            respuesta,
            timezone.localtime(propio.fecha_hora).strftime("%d/%m/%Y"),
        )
        self.assertContains(respuesta, "$20.000")
        self.assertContains(
            respuesta,
            reverse("catalogo:comprobante_pedido", args=[propio.codigo]),
        )
        self.assertNotContains(respuesta, ajeno.codigo)

    def test_usuario_sin_pedidos_ve_lista_vacia(self):
        respuesta = self.client.get(reverse("catalogo:mis_pedidos"))

        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, "Aún no tienes pedidos.")

    def test_visitante_no_puede_consultar_mis_pedidos(self):
        url = reverse("catalogo:mis_pedidos")
        respuesta = Client().get(url)

        self.assertEqual(respuesta.status_code, 302)
        self.assertEqual(
            respuesta.url,
            f"{reverse('catalogo:iniciar_sesion')}?next={url}",
        )

    def test_visitante_no_puede_consultar_comprobante(self):
        pedido = self.crear_pedido(self.usuario, "PED-PRIV001")

        respuesta = Client().get(
            reverse("catalogo:comprobante_pedido", args=[pedido.codigo])
        )

        self.assertEqual(respuesta.status_code, 302)
        self.assertNotContains(respuesta, pedido.correo, status_code=302)

    def test_usuario_no_puede_consultar_comprobante_ajeno(self):
        pedido_ajeno = self.crear_pedido(
            self.otro_usuario,
            "PED-AJEN0001",
        )

        respuesta = self.client.get(
            reverse("catalogo:comprobante_pedido", args=[pedido_ajeno.codigo])
        )

        self.assertEqual(respuesta.status_code, 404)
        self.assertNotContains(respuesta, pedido_ajeno.correo, status_code=404)

    def test_codigo_manipulado_no_da_acceso_al_comprobante(self):
        pedido = self.crear_pedido(self.usuario, "PED-PRPI0001")
        codigo_manipulado = pedido.codigo[:-1] + "2"

        respuesta = self.client.get(
            reverse("catalogo:comprobante_pedido", args=[codigo_manipulado])
        )

        self.assertEqual(respuesta.status_code, 404)
        self.assertNotContains(respuesta, pedido.correo, status_code=404)

    def test_pedido_historico_no_es_visible_para_usuario_regular(self):
        pedido_historico = self.crear_pedido(None, "PED-HIST001")

        respuesta = self.client.get(
            reverse("catalogo:comprobante_pedido", args=[pedido_historico.codigo])
        )

        self.assertEqual(respuesta.status_code, 404)
        self.assertIsNone(pedido_historico.usuario_id)

    def test_staff_con_permiso_existente_consulta_historico_no_pedidos_ajenos(self):
        permiso = Permission.objects.get(
            content_type__app_label="catalogo",
            content_type__model="pedido",
            codename="view_pedido",
        )
        grupo, _ = Group.objects.get_or_create(name="Bodega")
        grupo.permissions.add(permiso)
        staff = User.objects.create_user(
            username="bodega_comprobantes",
            password="G4!T7r#vQ2zP9@kL5mN8",
            is_staff=True,
        )
        staff.groups.add(grupo)
        historico = self.crear_pedido(None, "PED-HIST002")
        ajeno = self.crear_pedido(self.otro_usuario, "PED-OTRO0002")
        cliente_staff = Client()
        cliente_staff.force_login(staff)

        respuesta_historico = cliente_staff.get(
            reverse("catalogo:comprobante_pedido", args=[historico.codigo])
        )
        respuesta_ajeno = cliente_staff.get(
            reverse("catalogo:comprobante_pedido", args=[ajeno.codigo])
        )

        self.assertEqual(respuesta_historico.status_code, 200)
        self.assertEqual(respuesta_ajeno.status_code, 404)

    def test_no_permite_pedir_mas_que_el_stock(self):
        respuesta = self.client.post(
            reverse("catalogo:crear_pedido", args=[self.juego.id]),
            self.datos_formulario(4),
        )
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(Pedido.objects.count(), 0)
        self.assertEqual(Juego.objects.get(id=self.juego.id).stock, 3)
        self.assertContains(respuesta, "No hay suficiente stock")

    def test_stock_insuficiente_no_crea_pedido_ni_modifica_stock(self):
        respuesta = self.client.post(
            reverse("catalogo:crear_pedido", args=[self.juego.id]),
            self.datos_formulario(5),
        )
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(Pedido.objects.count(), 0)
        self.assertEqual(Juego.objects.get(id=self.juego.id).stock, 3)

    def test_post_valido_redirige_al_comprobante(self):
        respuesta = self.client.post(
            reverse("catalogo:crear_pedido", args=[self.juego.id]),
            self.datos_formulario(),
        )
        pedido = Pedido.objects.get()
        self.assertRedirects(
            respuesta,
            reverse("catalogo:comprobante_pedido", args=[pedido.codigo]),
        )

    def test_codigo_es_unico(self):
        for nombre in ("Ana Pérez", "Luis Soto"):
            datos = self.datos_formulario()
            datos["nombre_cliente"] = nombre
            self.client.post(
                reverse("catalogo:crear_pedido", args=[self.juego.id]),
                datos,
            )
        codigos = list(Pedido.objects.values_list("codigo", flat=True))
        self.assertEqual(len(codigos), 2)
        self.assertEqual(len(set(codigos)), 2)
        self.assertTrue(all(len(codigo) <= 12 for codigo in codigos))

    def test_comprobante_responde_200(self):
        self.client.post(
            reverse("catalogo:crear_pedido", args=[self.juego.id]),
            self.datos_formulario(),
        )
        codigo = Pedido.objects.get().codigo
        respuesta = self.client.get(
            reverse("catalogo:comprobante_pedido", args=[codigo])
        )
        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, "Ana Pérez")
        self.assertContains(respuesta, "$10.000")

    def test_comprobante_y_recarga_no_duplican_pedido_ni_stock(self):
        respuesta = self.client.post(
            reverse("catalogo:crear_pedido", args=[self.juego.id]),
            self.datos_formulario(),
        )
        codigo = Pedido.objects.get().codigo
        url_comprobante = reverse("catalogo:comprobante_pedido", args=[codigo])
        self.assertEqual(respuesta.url, url_comprobante)
        self.assertEqual(self.client.get(url_comprobante).status_code, 200)
        self.assertEqual(self.client.get(url_comprobante).status_code, 200)
        self.assertEqual(Pedido.objects.count(), 1)
        self.assertEqual(Juego.objects.get(id=self.juego.id).stock, 2)

    def test_codigo_inexistente_devuelve_404(self):
        respuesta = self.client.get(
            reverse("catalogo:comprobante_pedido", args=["PED-XXXXXXXX"])
        )
        self.assertEqual(respuesta.status_code, 404)


class PublicApiTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.categoria = Categoria.objects.create(nombre="API Estrategia")
        cls.otra_categoria = Categoria.objects.create(nombre="API Familiar")
        cls.juego = Juego.objects.create(
            categoria=cls.categoria,
            nombre="Juego API",
            descripcion="Descripción pública.",
            imagen="juegos/catan.png",
            precio=12000,
            cantidad_jugadores=4,
            edad_minima=8,
            stock=5,
            disponible=True,
        )
        cls.juego_no_disponible = Juego.objects.create(
            categoria=cls.otra_categoria,
            nombre="Juego no disponible API",
            descripcion="No disponible para compra.",
            imagen="juegos/dixit.png",
            precio=9000,
            cantidad_jugadores=3,
            edad_minima=6,
            stock=0,
            disponible=False,
        )

    def test_listado_publico_de_categorias_es_json(self):
        respuesta = self.client.get(reverse("api-categoria-list"))

        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(respuesta["Content-Type"], "application/json")
        self.assertEqual(len(respuesta.data), 2)
        self.assertEqual(
            set(respuesta.data[0]),
            {"id", "nombre"},
        )
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_detalle_de_categoria_existente(self):
        respuesta = self.client.get(
            reverse("api-categoria-detail", args=[self.categoria.pk])
        )

        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(respuesta.data, {
            "id": self.categoria.pk,
            "nombre": "API Estrategia",
        })

    def test_categoria_inexistente_devuelve_404_json(self):
        respuesta = self.client.get(
            reverse("api-categoria-detail", args=[999999])
        )

        self.assertEqual(respuesta.status_code, 404)
        self.assertEqual(respuesta["Content-Type"], "application/json")

    def test_listado_publico_de_juegos_incluye_no_disponibles_y_solo_datos_publicos(self):
        respuesta = self.client.get(reverse("api-juego-list"))

        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(respuesta["Content-Type"], "application/json")
        self.assertEqual(len(respuesta.data), 2)
        respuesta_con_formato = self.client.get(
            reverse("api-juego-list"),
            {"format": "json"},
        )
        self.assertEqual(respuesta_con_formato.status_code, 200)
        self.assertEqual(respuesta_con_formato["Content-Type"], "application/json")
        juego = next(
            item for item in respuesta.data if item["id"] == self.juego.pk
        )
        self.assertEqual(
            set(juego),
            {
                "id",
                "nombre",
                "descripcion",
                "precio",
                "categoria",
                "disponible",
                "stock",
                "imagen",
            },
        )
        self.assertEqual(juego["categoria"]["nombre"], "API Estrategia")
        self.assertEqual(juego["precio"], 12000)
        self.assertEqual(juego["stock"], 5)
        self.assertTrue(juego["disponible"])
        self.assertTrue(juego["imagen"].endswith("/media/juegos/catan.png"))
        self.assertTrue(
            any(
                item["id"] == self.juego_no_disponible.pk
                and item["disponible"] is False
                and item["stock"] == 0
                for item in respuesta.data
            )
        )

    def test_detalle_de_juego_existente(self):
        respuesta = self.client.get(
            reverse("api-juego-detail", args=[self.juego.pk])
        )

        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(respuesta.data["nombre"], "Juego API")
        self.assertEqual(respuesta.data["categoria"]["id"], self.categoria.pk)

    def test_juego_inexistente_devuelve_404_json(self):
        respuesta = self.client.get(
            reverse("api-juego-detail", args=[999999])
        )

        self.assertEqual(respuesta.status_code, 404)
        self.assertEqual(respuesta["Content-Type"], "application/json")

    def test_filtro_de_juegos_por_categoria(self):
        respuesta = self.client.get(
            reverse("api-juego-list"),
            {"categoria": self.categoria.pk},
        )

        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual([juego["id"] for juego in respuesta.data], [self.juego.pk])

    def test_busqueda_por_nombre_no_distingue_mayusculas(self):
        respuesta = self.client.get(
            reverse("api-juego-list"),
            {"search": "jUeGo aPi"},
        )

        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual([juego["id"] for juego in respuesta.data], [self.juego.pk])

    def test_filtro_de_disponibilidad(self):
        url = reverse("api-juego-list")
        for disponibilidad, juego_esperado in (
            ("true", self.juego),
            ("false", self.juego_no_disponible),
        ):
            with self.subTest(disponible=disponibilidad):
                respuesta = self.client.get(
                    url,
                    {"disponible": disponibilidad},
                )

                self.assertEqual(respuesta.status_code, 200)
                self.assertEqual(
                    [juego["id"] for juego in respuesta.data],
                    [juego_esperado.pk],
                )

    def test_filtro_de_precio_minimo(self):
        respuesta = self.client.get(
            reverse("api-juego-list"),
            {"precio_min": "10000"},
        )

        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual([juego["id"] for juego in respuesta.data], [self.juego.pk])

    def test_filtro_de_precio_maximo(self):
        respuesta = self.client.get(
            reverse("api-juego-list"),
            {"precio_max": "10000"},
        )

        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(
            [juego["id"] for juego in respuesta.data],
            [self.juego_no_disponible.pk],
        )

    def test_filtros_de_juegos_se_pueden_combinar(self):
        respuesta = self.client.get(
            reverse("api-juego-list"),
            {
                "categoria": self.categoria.pk,
                "disponible": "true",
                "precio_min": "10000",
                "precio_max": "15000",
            },
        )

        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual([juego["id"] for juego in respuesta.data], [self.juego.pk])

    def test_filtros_invalidos_devuelven_error_400_json(self):
        url = reverse("api-juego-list")
        consultas_invalidas = (
            {"categoria": "texto"},
            {"categoria": "999999999999999999999"},
            {"disponible": "quizas"},
            {"precio_min": "no-es-un-numero"},
            {"precio_max": "-1"},
            {"precio_min": "2147483648"},
            {"precio_min": "20000", "precio_max": "10000"},
            {"otro_parametro": "valor"},
        )

        for parametros in consultas_invalidas:
            with self.subTest(parametros=parametros):
                respuesta = self.client.get(url, parametros)

                self.assertEqual(respuesta.status_code, 400)
                self.assertEqual(respuesta["Content-Type"], "application/json")

    def test_categoria_inexistente_en_filtro_devuelve_error_400(self):
        respuesta = self.client.get(
            reverse("api-juego-list"),
            {"categoria": "999999"},
        )

        self.assertEqual(respuesta.status_code, 400)
        self.assertEqual(respuesta["Content-Type"], "application/json")

    def test_busqueda_sin_resultados_devuelve_lista_vacia(self):
        respuesta = self.client.get(
            reverse("api-juego-list"),
            {"search": "nombre inexistente"},
        )

        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(respuesta.data, [])

    def test_visitantes_no_pueden_escribir_en_recursos_api(self):
        urls = (
            reverse("api-categoria-list"),
            reverse("api-categoria-detail", args=[self.categoria.pk]),
            reverse("api-juego-list"),
            reverse("api-juego-detail", args=[self.juego.pk]),
        )
        for url in urls:
            for metodo in ("post", "put", "patch", "delete"):
                with self.subTest(url=url, metodo=metodo):
                    respuesta = getattr(self.client, metodo)(
                        url,
                        data={},
                        format="json",
                    )
                    self.assertEqual(respuesta.status_code, 405)
                    self.assertEqual(respuesta["Content-Type"], "application/json")


class JwtApiTests(APITestCase):
    password = "JwtTest!StrongPassword42"

    @classmethod
    def setUpTestData(cls):
        cls.usuario = User.objects.create_user(
            username="usuario_jwt",
            password=cls.password,
        )

    def obtener_tokens(self):
        return self.client.post(
            reverse("token_obtain_pair"),
            {
                "username": self.usuario.username,
                "password": self.password,
            },
            format="json",
        )

    def test_usuario_valido_obtiene_y_autentica_tokens(self):
        respuesta = self.obtener_tokens()

        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(set(respuesta.data), {"access", "refresh"})
        self.assertNotIn(self.password, str(respuesta.data))

        token = AccessToken(respuesta.data["access"])
        self.assertEqual(token["user_id"], str(self.usuario.pk))
        self.assertNotIn("password", token)
        self.assertNotIn("email", token)

        solicitud = APIRequestFactory().get(
            "/api/juegos/",
            HTTP_AUTHORIZATION=f"Bearer {respuesta.data['access']}",
        )
        autenticacion = JWTAuthentication().authenticate(Request(solicitud))
        self.assertIsNotNone(autenticacion)
        self.assertEqual(autenticacion[0], self.usuario)

    def test_credenciales_incorrectas_son_rechazadas(self):
        respuesta = self.client.post(
            reverse("token_obtain_pair"),
            {
                "username": self.usuario.username,
                "password": "ContrasenaIncorrecta!123",
            },
            format="json",
        )

        self.assertEqual(respuesta.status_code, 401)
        self.assertNotIn("access", respuesta.data)
        self.assertNotIn("refresh", respuesta.data)
        self.assertNotIn("ContrasenaIncorrecta!123", str(respuesta.data))

    def test_token_invalido_es_rechazado(self):
        respuesta = self.client.get(
            reverse("api-juego-list"),
            HTTP_AUTHORIZATION="Bearer token-invalido",
        )

        self.assertEqual(respuesta.status_code, 401)

    def test_token_expirado_es_rechazado(self):
        token = AccessToken.for_user(self.usuario)
        token.set_exp(lifetime=timedelta(seconds=-1))

        respuesta = self.client.get(
            reverse("api-juego-list"),
            HTTP_AUTHORIZATION=f"Bearer {token}",
        )

        self.assertEqual(respuesta.status_code, 401)

    def test_refresh_valido_renueva_access_token(self):
        par = self.obtener_tokens()
        respuesta = self.client.post(
            reverse("token_refresh"),
            {"refresh": par.data["refresh"]},
            format="json",
        )

        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(set(respuesta.data), {"access"})
        self.assertEqual(
            AccessToken(respuesta.data["access"])["user_id"],
            str(self.usuario.pk),
        )

    def test_refresh_invalido_es_rechazado(self):
        respuesta = self.client.post(
            reverse("token_refresh"),
            {"refresh": "refresh-invalido"},
            format="json",
        )

        self.assertEqual(respuesta.status_code, 401)

    def test_api_publica_sigue_disponible_sin_token(self):
        for endpoint in ("api-categoria-list", "api-juego-list"):
            with self.subTest(endpoint=endpoint):
                respuesta = self.client.get(reverse(endpoint))
                self.assertEqual(respuesta.status_code, 200)

    def test_tokens_no_se_insertan_en_paginas_html(self):
        par = self.obtener_tokens()
        self.assertEqual(par.status_code, 200)

        for endpoint in ("catalogo:catalogo", "catalogo:iniciar_sesion"):
            with self.subTest(endpoint=endpoint):
                respuesta = self.client.get(reverse(endpoint))
                contenido = respuesta.content.decode()
                self.assertNotIn(par.data["access"], contenido)
                self.assertNotIn(par.data["refresh"], contenido)


class PrivatePedidoApiTests(APITestCase):
    password = "PedidoApi!StrongPassword42"

    @classmethod
    def setUpTestData(cls):
        cls.categoria = Categoria.objects.create(nombre="API Pedidos")
        cls.usuario = User.objects.create_user(
            username="comprador_api",
            password=cls.password,
        )
        cls.otro_usuario = User.objects.create_user(
            username="otro_comprador_api",
            password=cls.password,
        )
        cls.juego = Juego.objects.create(
            categoria=cls.categoria,
            nombre="Juego API pedidos",
            descripcion="Juego disponible para pedidos API.",
            imagen="juegos/api-pedidos.png",
            precio=15000,
            cantidad_jugadores=4,
            edad_minima=8,
            stock=5,
            disponible=True,
        )
        cls.juego_no_disponible = Juego.objects.create(
            categoria=cls.categoria,
            nombre="Juego no disponible API pedidos",
            descripcion="Juego no disponible para pedidos API.",
            imagen="juegos/api-pedidos-agotado.png",
            precio=10000,
            cantidad_jugadores=2,
            edad_minima=6,
            stock=3,
            disponible=False,
        )

    def setUp(self):
        respuesta = self.client.post(
            reverse("token_obtain_pair"),
            {
                "username": self.usuario.username,
                "password": self.password,
            },
            format="json",
        )
        self.assertEqual(respuesta.status_code, 200)
        self.client.credentials(
            HTTP_AUTHORIZATION=f"Bearer {respuesta.data['access']}"
        )

    def datos_pedido(self, **cambios):
        datos = {
            "juego": self.juego.pk,
            "nombre_cliente": "Comprador API",
            "correo": "comprador.api@example.com",
            "telefono": "+56 9 1234 5678",
            "cantidad": 1,
        }
        datos.update(cambios)
        return datos

    def crear_pedido(self, usuario, codigo, **cambios):
        datos = {
            "usuario": usuario,
            "juego": self.juego,
            "nombre_cliente": "Cliente de prueba",
            "correo": "cliente@example.com",
            "telefono": "+56 9 1234 5678",
            "cantidad": 1,
            "codigo": codigo,
        }
        datos.update(cambios)
        return Pedido.objects.create(**datos)

    def test_sin_token_no_puede_listar_pedidos(self):
        respuesta = APIClient().get(reverse("api-pedido-list"))

        self.assertEqual(respuesta.status_code, 401)

    def test_token_invalido_no_puede_listar_pedidos(self):
        self.client.credentials(HTTP_AUTHORIZATION="Bearer token-invalido")

        respuesta = self.client.get(reverse("api-pedido-list"))

        self.assertEqual(respuesta.status_code, 401)

    def test_token_expirado_no_puede_listar_pedidos(self):
        token = AccessToken.for_user(self.usuario)
        token.set_exp(lifetime=timedelta(seconds=-1))
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")

        respuesta = self.client.get(reverse("api-pedido-list"))

        self.assertEqual(respuesta.status_code, 401)

    def test_usuario_lista_exclusivamente_sus_pedidos(self):
        propio = self.crear_pedido(self.usuario, "PED-API00001")
        ajeno = self.crear_pedido(
            self.otro_usuario,
            "PED-API00002",
            correo="privado.ajeno@example.com",
        )

        respuesta = self.client.get(reverse("api-pedido-list"))

        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(
            [pedido["id"] for pedido in respuesta.data],
            [propio.pk],
        )
        self.assertNotIn(ajeno.codigo, str(respuesta.data))
        self.assertNotIn("privado.ajeno@example.com", str(respuesta.data))

    def test_usuario_consulta_un_pedido_propio(self):
        propio = self.crear_pedido(self.usuario, "PED-API00003")

        respuesta = self.client.get(
            reverse("api-pedido-detail", args=[propio.pk])
        )

        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(respuesta.data["codigo"], propio.codigo)
        self.assertEqual(respuesta.data["juego"]["id"], self.juego.pk)

    def test_usuario_no_consulta_pedido_ajeno(self):
        ajeno = self.crear_pedido(
            self.otro_usuario,
            "PED-API00004",
            correo="correo.privado@example.com",
        )

        respuesta = self.client.get(
            reverse("api-pedido-detail", args=[ajeno.pk])
        )

        self.assertEqual(respuesta.status_code, 404)
        self.assertNotIn(ajeno.codigo, str(respuesta.data))
        self.assertNotIn("correo.privado@example.com", str(respuesta.data))

    def test_usuario_autenticado_crea_pedido_y_se_descuenta_stock(self):
        respuesta = self.client.post(
            reverse("api-pedido-list"),
            self.datos_pedido(cantidad=2),
            format="json",
        )

        pedido = Pedido.objects.get()
        self.assertEqual(respuesta.status_code, 201)
        self.assertEqual(pedido.usuario, self.usuario)
        self.assertEqual(pedido.juego, self.juego)
        self.assertEqual(pedido.cantidad, 2)
        self.assertTrue(pedido.codigo.startswith("PED-"))
        self.assertEqual(respuesta.data["total"], 30000)
        self.assertNotIn("usuario", respuesta.data)
        self.assertEqual(
            Juego.objects.get(pk=self.juego.pk).stock,
            3,
        )

    def test_cliente_no_puede_enviar_propietario(self):
        for campo in ("usuario", "usuario_id"):
            with self.subTest(campo=campo):
                respuesta = self.client.post(
                    reverse("api-pedido-list"),
                    self.datos_pedido(**{campo: self.otro_usuario.pk}),
                    format="json",
                )

                self.assertEqual(respuesta.status_code, 400)
                self.assertEqual(Pedido.objects.count(), 0)
                self.assertEqual(
                    Juego.objects.get(pk=self.juego.pk).stock,
                    5,
                )

    def test_stock_insuficiente_rechaza_pedido_sin_descontar(self):
        Juego.objects.filter(pk=self.juego.pk).update(stock=1)

        respuesta = self.client.post(
            reverse("api-pedido-list"),
            self.datos_pedido(cantidad=2),
            format="json",
        )

        self.assertEqual(respuesta.status_code, 400)
        self.assertEqual(Pedido.objects.count(), 0)
        self.assertEqual(Juego.objects.get(pk=self.juego.pk).stock, 1)

    def test_juego_no_disponible_rechaza_pedido_sin_descontar(self):
        respuesta = self.client.post(
            reverse("api-pedido-list"),
            self.datos_pedido(juego=self.juego_no_disponible.pk),
            format="json",
        )

        self.assertEqual(respuesta.status_code, 404)
        self.assertEqual(Pedido.objects.count(), 0)
        self.assertEqual(
            Juego.objects.get(pk=self.juego_no_disponible.pk).stock,
            3,
        )

    def test_cantidad_invalida_rechaza_pedido_sin_descontar(self):
        for cantidad in (0, 6):
            with self.subTest(cantidad=cantidad):
                respuesta = self.client.post(
                    reverse("api-pedido-list"),
                    self.datos_pedido(cantidad=cantidad),
                    format="json",
                )

                self.assertEqual(respuesta.status_code, 400)
                self.assertEqual(Pedido.objects.count(), 0)
                self.assertEqual(
                    Juego.objects.get(pk=self.juego.pk).stock,
                    5,
                )

    def test_error_al_guardar_pedido_revierte_descuento_de_stock(self):
        pedido_existente = self.crear_pedido(
            self.usuario,
            "PED-API00005",
        )

        with patch(
            "catalogo.services._generar_codigo_pedido",
            return_value=pedido_existente.codigo,
        ):
            with self.assertRaises(IntegrityError):
                self.client.post(
                    reverse("api-pedido-list"),
                    self.datos_pedido(cantidad=2),
                    format="json",
                )

        self.assertEqual(Pedido.objects.count(), 1)
        self.assertEqual(Juego.objects.get(pk=self.juego.pk).stock, 5)

    def test_put_patch_y_delete_son_rechazados(self):
        pedido = self.crear_pedido(self.usuario, "PED-API00006")
        url = reverse("api-pedido-detail", args=[pedido.pk])

        for metodo in ("put", "patch", "delete"):
            with self.subTest(metodo=metodo):
                respuesta = getattr(self.client, metodo)(
                    url,
                    data={},
                    format="json",
                )
                self.assertEqual(respuesta.status_code, 405)

    def test_pedidos_historicos_no_aparecen_y_no_se_pueden_consultar(self):
        historico = self.crear_pedido(
            None,
            "PED-API00007",
            correo="historico@example.com",
        )

        listado = self.client.get(reverse("api-pedido-list"))
        detalle = self.client.get(
            reverse("api-pedido-detail", args=[historico.pk])
        )

        self.assertEqual(listado.status_code, 200)
        self.assertNotIn(historico.codigo, str(listado.data))
        self.assertNotIn("historico@example.com", str(listado.data))
        self.assertEqual(detalle.status_code, 404)
        self.assertIsNone(historico.usuario_id)


class AdminPermissionTests(TestCase):
    password = "AdminTests!StrongPassword42"

    @classmethod
    def setUpTestData(cls):
        cls.superusuario = User.objects.create_superuser(
            username="superusuario_pruebas",
            email="admin@example.com",
            password=cls.password,
        )
        cls.cliente = User.objects.create_user(
            username="cliente_admin_pruebas",
            password=cls.password,
        )
        cls.grupo_bodega = Group.objects.create(name="Bodega")

        permisos_bodega = []
        permisos_por_modelo = {
            "categoria": ("add", "change", "view"),
            "juego": ("add", "change", "view"),
            "pedido": ("view",),
        }
        for modelo, acciones in permisos_por_modelo.items():
            permisos_bodega.extend(
                Permission.objects.get(
                    content_type__app_label="catalogo",
                    content_type__model=modelo,
                    codename=f"{accion}_{modelo}",
                )
                for accion in acciones
            )
        cls.grupo_bodega.permissions.set(permisos_bodega)

        cls.bodega = User.objects.create_user(
            username="bodega_pruebas",
            password=cls.password,
            is_staff=True,
        )
        cls.bodega.groups.add(cls.grupo_bodega)

        cls.categoria = Categoria.objects.create(nombre="Admin pruebas")
        cls.juego = Juego.objects.create(
            categoria=cls.categoria,
            nombre="Juego admin",
            descripcion="Juego para pruebas administrativas.",
            imagen="juegos/admin-pruebas.png",
            precio=12000,
            cantidad_jugadores=4,
            edad_minima=8,
            stock=5,
            disponible=True,
        )
        cls.pedido = Pedido.objects.create(
            usuario=cls.cliente,
            juego=cls.juego,
            nombre_cliente="Cliente administrativo",
            correo="cliente.admin@example.com",
            telefono="+56 9 1234 5678",
            cantidad=1,
            codigo="PED-ADMIN001",
        )

    def test_superusuario_administra_categorias_juegos_y_pedidos(self):
        self.client.force_login(self.superusuario)

        self.assertEqual(
            self.client.get(reverse("admin:index")).status_code,
            200,
        )
        for nombre_modelo in ("categoria", "juego", "pedido"):
            with self.subTest(modelo=nombre_modelo):
                respuesta = self.client.get(
                    reverse(f"admin:catalogo_{nombre_modelo}_changelist")
                )
                self.assertEqual(respuesta.status_code, 200)
                for accion in ("add", "change", "delete", "view"):
                    self.assertTrue(
                        self.superusuario.has_perm(
                            f"catalogo.{accion}_{nombre_modelo}"
                        )
                    )

    def test_bodega_accede_al_admin_y_consulta_catalogo_y_pedidos(self):
        self.client.force_login(self.bodega)

        self.assertEqual(
            self.client.get(reverse("admin:index")).status_code,
            200,
        )
        for nombre_modelo in ("categoria", "juego", "pedido"):
            with self.subTest(modelo=nombre_modelo):
                respuesta = self.client.get(
                    reverse(f"admin:catalogo_{nombre_modelo}_changelist")
                )
                self.assertEqual(respuesta.status_code, 200)

        respuesta_juegos = self.client.get(
            reverse("admin:catalogo_juego_changelist")
        )
        self.assertContains(respuesta_juegos, str(self.juego.stock))

    def test_bodega_actualiza_stock_con_permiso_change_juego(self):
        self.client.force_login(self.bodega)
        url = reverse("admin:catalogo_juego_change", args=[self.juego.pk])

        respuesta = self.client.post(
            url,
            {
                "categoria": self.categoria.pk,
                "nombre": self.juego.nombre,
                "descripcion": self.juego.descripcion,
                "precio": self.juego.precio,
                "cantidad_jugadores": self.juego.cantidad_jugadores,
                "edad_minima": self.juego.edad_minima,
                "stock": 12,
                "disponible": "on",
                "_save": "Guardar",
            },
        )

        self.assertEqual(respuesta.status_code, 302)
        self.juego.refresh_from_db()
        self.assertEqual(self.juego.stock, 12)

    def test_bodega_no_administra_usuarios_permisos_ni_elimina_pedidos(self):
        self.client.force_login(self.bodega)
        permisos_originales = set(
            self.grupo_bodega.permissions.values_list("pk", flat=True)
        )

        rutas_prohibidas = (
            reverse("admin:auth_user_changelist"),
            reverse("admin:auth_user_add"),
            reverse("admin:auth_user_change", args=[self.cliente.pk]),
            reverse("admin:auth_group_add"),
            reverse(
                "admin:auth_group_change",
                args=[self.grupo_bodega.pk],
            ),
        )
        for url in rutas_prohibidas:
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 403)

        respuesta_grupo = self.client.post(
            reverse(
                "admin:auth_group_change",
                args=[self.grupo_bodega.pk],
            ),
            {
                "name": "Bodega privilegiada",
                "permissions": list(permisos_originales),
            },
        )
        self.assertEqual(respuesta_grupo.status_code, 403)
        respuesta_usuario = self.client.post(
            reverse("admin:auth_user_change", args=[self.cliente.pk]),
            {
                "username": self.cliente.username,
                "is_staff": "on",
                "is_superuser": "on",
                "_save": "Guardar",
            },
        )
        self.assertEqual(respuesta_usuario.status_code, 403)
        respuesta_alta_usuario = self.client.post(
            reverse("admin:auth_user_add"),
            {
                "username": "usuario_escalado",
                "password1": self.password,
                "password2": self.password,
                "is_staff": "on",
                "is_superuser": "on",
                "_save": "Guardar",
            },
        )
        self.assertEqual(respuesta_alta_usuario.status_code, 403)
        self.assertFalse(
            User.objects.get(pk=self.cliente.pk).is_superuser
        )
        self.assertFalse(User.objects.filter(username="usuario_escalado").exists())

        url_eliminar_pedido = reverse(
            "admin:catalogo_pedido_delete",
            args=[self.pedido.pk],
        )
        self.assertEqual(self.client.get(url_eliminar_pedido).status_code, 403)
        self.assertEqual(
            self.client.post(url_eliminar_pedido, {"post": "yes"}).status_code,
            403,
        )
        self.assertTrue(Pedido.objects.filter(pk=self.pedido.pk).exists())
        self.assertEqual(
            set(self.grupo_bodega.permissions.values_list("pk", flat=True)),
            permisos_originales,
        )

        self.assertFalse(self.bodega.has_perm("auth.view_user"))
        self.assertFalse(self.bodega.has_perm("auth.change_group"))
        self.assertFalse(self.bodega.has_perm("catalogo.delete_pedido"))

    def test_cliente_normal_no_accede_al_panel_administrativo(self):
        self.client.force_login(self.cliente)

        respuesta = self.client.get(reverse("admin:index"))

        self.assertEqual(respuesta.status_code, 302)
        self.assertIn(reverse("admin:login"), respuesta.url)

    def test_bodega_no_consulta_pedidos_ajenos_mediante_api_privada(self):
        cliente_api = APIClient()
        respuesta_token = cliente_api.post(
            reverse("token_obtain_pair"),
            {
                "username": self.bodega.username,
                "password": self.password,
            },
            format="json",
        )
        cliente_api.credentials(
            HTTP_AUTHORIZATION=f"Bearer {respuesta_token.data['access']}"
        )

        respuesta_lista = cliente_api.get(reverse("api-pedido-list"))
        respuesta_detalle = cliente_api.get(
            reverse("api-pedido-detail", args=[self.pedido.pk])
        )

        self.assertEqual(respuesta_lista.status_code, 200)
        self.assertEqual(respuesta_lista.data, [])
        self.assertEqual(respuesta_detalle.status_code, 404)
        self.assertNotIn(self.pedido.codigo, str(respuesta_detalle.data))
