# Tienda de Juegos de Mesa

Aplicación web desarrollada con Django para administrar y consultar un catálogo de juegos de mesa, controlar stock y registrar pedidos asociados a usuarios autenticados.

## Funcionalidades

- Panel administrativo de Django.
- Gestión de categorías.
- Gestión de juegos e imágenes.
- Control de precio y stock.
- Catálogo público.
- Búsqueda por nombre y descripción.
- Filtro por categoría.
- Detalle del juego.
- Estados Disponible y Agotado.
- Registro e inicio y cierre de sesión.
- Pedidos disponibles para usuarios autenticados.
- Sección Mis pedidos filtrada por usuario.
- Validaciones de nombre, correo, teléfono y cantidad.
- Cantidad máxima de 5 unidades.
- Descuento transaccional y seguro de stock.
- Código único de pedido con formato `PED-XXXXXXXX`.
- Comprobantes privados para el propietario del pedido.
- Acceso de personal autorizado a comprobantes históricos sin propietario.
- API REST JSON pública de solo lectura para categorías y juegos.
- Prevención de pedidos duplicados al recargar mediante POST-Redirect-GET.
- Usuario administrador.
- Usuario de personal Bodega con permisos limitados.
- Pruebas automatizadas.

## Tecnologías utilizadas

- Python 3.15.2
- Django 6.1.3
- Django REST Framework 3.18.3
- Simple JWT 5.5.1
- Gunicorn 27.0.1
- WhiteNoise 6.12.0
- PyJWT 2.15.1
- SQLite
- HTML5
- CSS3
- Pillow
- Git

## Estructura principal

- `tienda_juegos/`: configuración, URLs y archivos de entrada del proyecto Django.
- `railway_start.py`: inicialización segura del volumen y arranque de Gunicorn en Railway.
- `catalogo/`: aplicación principal con modelos, formularios, vistas, administración y pruebas.
- `catalogo/templates/`: plantillas HTML del catálogo, detalles, pedidos y comprobantes.
- `catalogo/static/`: hoja de estilos CSS de la aplicación.
- `catalogo/templatetags/`: filtro de precios en pesos chilenos.
- `media/juegos/`: portadas finales de las cajas, almacenadas localmente.
- `db.sqlite3`: base de datos SQLite incluida para la evaluación.
- `manage.py`: utilidad de administración de Django.
- `requirements.txt`: dependencias necesarias para instalar el proyecto.

## API pública

La API devuelve JSON y permite únicamente consultas:

- `GET /api/categorias/`: listar categorías.
- `GET /api/categorias/{id}/`: consultar una categoría.
- `GET /api/juegos/`: listar juegos, incluidos los no disponibles.
- `GET /api/juegos/{id}/`: consultar un juego.

El listado de juegos acepta filtros combinables y búsqueda por nombre sin distinguir mayúsculas:

```text
/api/juegos/?categoria=1
/api/juegos/?search=catan
/api/juegos/?disponible=true
/api/juegos/?precio_min=10000
/api/juegos/?precio_max=30000
/api/juegos/?categoria=1&disponible=true
```

Los parámetros no válidos, rangos de precio invertidos y categorías inexistentes responden `400 Bad Request`.
Los endpoints de juegos exponen los datos del catálogo, el stock, la disponibilidad y la ruta de imagen. No exponen usuarios, pedidos ni credenciales. Las operaciones de escritura responden `405 Method Not Allowed`.

## Autenticación JWT

La autenticación JWT se limita a la API; el inicio de sesión HTML continúa usando sesiones Django. Los endpoints del catálogo siguen siendo públicos. La API privada de pedidos exige un access token.

- `POST /api/token/`: recibe `username` y `password`; devuelve `access` y `refresh`.
- `POST /api/token/refresh/`: recibe `refresh`; devuelve un nuevo `access`.
- Access token: expira en **15 minutos**.
- Refresh token: expira en **1 día**.

Para una API que requiera autenticación, el access token se envía en el encabezado `Authorization: Bearer <access>`. No se guarda ningún token en el proyecto ni se inserta en páginas HTML. Los tokens se firman con la `SECRET_KEY` de Django; configura `DJANGO_SECRET_KEY` desde una variable de entorno estable y privada. No se instaló la aplicación de blacklist, por lo que esta etapa no requiere migraciones.

Se fijó Simple JWT 5.5.1, cuyos requisitos publicados admiten Django ≥4.2, DRF ≥3.14 y Python ≥3.9. Sus clasificadores publicados llegan a Django 5.2 y Python 3.13; el proyecto usa Django 6.1.3 y Python 3.15.2, combinación fuera de esos clasificadores que se verificó localmente con `check` y las pruebas del proyecto.

## API privada de pedidos

Todas estas rutas requieren `Authorization: Bearer <access>` y devuelven únicamente pedidos cuyo propietario es el usuario del token:

- `GET /api/pedidos/`: listar pedidos propios; los pedidos históricos sin usuario quedan excluidos.
- `GET /api/pedidos/{id}/`: consultar un pedido propio. Pedidos ajenos o históricos responden `404`.
- `POST /api/pedidos/`: crear una compra. El cuerpo usa `juego` (ID), `nombre_cliente`, `correo`, `telefono` y `cantidad`.

Ejemplo de cuerpo JSON:

```json
{
  "juego": 1,
  "nombre_cliente": "Nombre del comprador",
  "correo": "comprador@example.com",
  "telefono": "+56 9 1234 5678",
  "cantidad": 1
}
```

La compra reutiliza las validaciones de `PedidoForm` y el mismo servicio de creación que el catálogo HTML. El servidor asigna el usuario y el código; `usuario` y `usuario_id` no son campos aceptados. La reserva de stock es una actualización condicional dentro de una transacción atómica para evitar ventas por sobrestock. `PUT`, `PATCH` y `DELETE` no están permitidos.

SQLite no aplica bloqueos de fila con `select_for_update`; el servicio usa una actualización condicional del stock para que compras simultáneas no sobrevendan unidades. SQLite sigue serializando escrituras, por lo que una contención alta puede causar un timeout; la transacción revierte el descuento y el pedido juntos.

## Instalación en Windows

1. Clonar el repositorio:

   ```powershell
   git clone https://github.com/Brandon3334/tienda-juegos-mesa.git
   ```

2. Entrar a la carpeta:

   ```powershell
   cd tienda-juegos-mesa
   ```

3. Crear el entorno virtual:

   ```powershell
   python -m venv .venv
   ```

4. Activarlo en PowerShell:

   ```powershell
   Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
   .\.venv\Scripts\Activate.ps1
   ```

5. Instalar las dependencias:

   ```powershell
   python -m pip install -r requirements.txt
   ```

6. Comprobar el proyecto:

   ```powershell
   python manage.py check
   ```

7. Ejecutar las migraciones:

   ```powershell
   python manage.py migrate
   ```

8. Ejecutar las pruebas:

   ```powershell
   python manage.py test
   ```

9. Iniciar el servidor:

   ```powershell
   python manage.py runserver
   ```

10. Abrir en el navegador:

   - Catálogo: <http://127.0.0.1:8000/>
   - Administración: <http://127.0.0.1:8000/admin/>

## Configuración por variables de entorno

El proyecto lee la configuración desde variables del proceso; no carga archivos `.env` automáticamente. `.env.example` sirve como referencia y `.env` está excluido de Git. En PowerShell se pueden definir variables para la sesión actual así:

```powershell
$env:DJANGO_ENV = "development"
$env:DJANGO_DEBUG = "true"
$env:DJANGO_SECRET_KEY = "REEMPLAZAR_POR_UNA_CLAVE_LOCAL_SEGURA"
$env:DJANGO_ALLOWED_HOSTS = "localhost,127.0.0.1,[::1]"
```

En desarrollo, el proyecto conserva valores locales seguros por defecto y genera una clave temporal si no se configura `DJANGO_SECRET_KEY`. Para producción se deben definir explícitamente:

```powershell
$env:DJANGO_ENV = "production"
$env:DJANGO_DEBUG = "false"
$env:DJANGO_SECRET_KEY = "CLAVE_PRIVADA_LARGA_Y_ESTABLE"
$env:DJANGO_ALLOWED_HOSTS = "tienda.example.com"
$env:DJANGO_CSRF_TRUSTED_ORIGINS = "https://tienda.example.com"
```

SMTP es opcional: si `DJANGO_EMAIL_HOST` no está definido o está vacío, producción usa el backend `django.core.mail.backends.dummy.EmailBackend` y descarta los mensajes. Si se configura un host, se activa el backend SMTP estándar de Django; por defecto utiliza TLS y el puerto 587. En ese caso, configura también las variables `DJANGO_EMAIL_PORT`, `DJANGO_EMAIL_USERNAME`, `DJANGO_EMAIL_PASSWORD`, `DJANGO_EMAIL_USE_TLS` y `DJANGO_EMAIL_USE_SSL` según el proveedor. La clave de Django, las credenciales SMTP y cualquier otro valor sensible deben configurarse en el entorno privado del servidor, nunca en Git. La clave debe permanecer estable para mantener válidos los tokens JWT. `DJANGO_ALLOWED_HOSTS` acepta nombres de host separados por comas, sin esquema, rutas ni `*`. `DJANGO_CSRF_TRUSTED_ORIGINS` acepta orígenes HTTPS; puede quedar vacío si el formulario se sirve desde el mismo origen.

En producción, las cookies de sesión y CSRF son `Secure`, se redirige HTTP a HTTPS y se activa HSTS por un año. `SECURE_HSTS_INCLUDE_SUBDOMAINS` y `SECURE_HSTS_PRELOAD` se mantienen desactivados hasta confirmar que todos los subdominios usan HTTPS y que el dominio cumple los requisitos de preload. CSRF y sus validadores siguen activos. El backend de correo de desarrollo escribe en la consola; en producción, los mensajes se descartan si no hay SMTP configurado.

Los archivos estáticos de aplicaciones se recopilan en `staticfiles/`, ignorada por Git, y WhiteNoise los sirve en producción. En desarrollo se pueden recopilar mediante:

```powershell
python manage.py collectstatic --noinput
```

La carpeta `media/` contiene portadas públicas. En producción, la ruta `/media/` sirve únicamente imágenes desde `MEDIA_ROOT`; la base de datos no se expone por esa ruta.

Para validar la configuración de producción con variables privadas cargadas, ejecutar `python manage.py check --deploy`. Las advertencias sobre HSTS para subdominios y preload permanecen intencionalmente hasta verificar las condiciones indicadas arriba.

## Preparación para Railway

La aplicación está preparada para Railway, pero todavía no se ha creado un servicio ni se ha publicado. Se conservará este repositorio y se usará Railway Free. La aplicación requiere:

- Un volumen persistente de Railway montado en `/data` (el plan Free permite uno de 0,5 GB).
- `DJANGO_DATA_DIR=/data`, que guarda `db.sqlite3` y `media/` fuera del checkout.
- El comando de inicio `python railway_start.py`. En el primer inicio copia la base y las imágenes incluidas en el repositorio solo si faltan en el volumen; no reemplaza datos ya existentes. Luego ejecuta migraciones, `collectstatic` y Gunicorn con un worker para mantener acotada la concurrencia de SQLite.
- `RAILPACK_PYTHON_VERSION=3.15.2`. Railway asigna `PORT`; el proceso lo usa para escuchar en todas las interfaces.
- Variables privadas de producción descritas arriba. Después de generar el dominio `*.up.railway.app`, se configura `DJANGO_ALLOWED_HOSTS` con el hostname y `DJANGO_CSRF_TRUSTED_ORIGINS` con su origen HTTPS.

Railway envía `X-Forwarded-Proto: https`; Django confía en ese encabezado únicamente en producción para reconocer el TLS terminado en el proxy y evitar bucles de redirección. El endpoint de medios entrega solo imágenes permitidas desde el volumen. Es adecuado para el volumen bajo de esta evaluación; si el catálogo o el tráfico crecen, conviene migrar medios a almacenamiento de objetos/CDN y SQLite a PostgreSQL.

Antes de crear/configurar el servicio, hacer una copia de seguridad local de `db.sqlite3` y `media/`. El script no modifica esos archivos locales. El marcador `.railway-initial-data-copied` impide volver a sembrar un volumen inicializado; si el marcador existe y falta la base, el inicio falla sin reemplazarla. No borrar ni recrear el volumen después de guardar pedidos.

## Datos incluidos

- 3 categorías.
- 6 juegos de demostración.
- 4 pedidos de demostración.
- Un juego agotado.
- Un juego no disponible.
- Portadas finales de las cajas almacenadas localmente.

## Usuarios y permisos

- Existe un superusuario llamado `admin`, con acceso completo a categorías, juegos y pedidos.
- Existe un usuario de personal llamado `bodega`, miembro del grupo `Bodega`.
- Bodega tiene `add`, `change` y `view` sobre categorías y juegos, y `view` sobre pedidos.
- Bodega no tiene permisos de usuarios/grupos ni `delete_pedido`; tampoco puede consultar pedidos ajenos mediante la API privada.
- `change_juego` es un permiso de modelo completo de Django Admin: permite editar otros campos del juego además del stock. No es una autorización limitada por campo.
- Las contraseñas no se incluyen en el repositorio ni en esta documentación.

## Pruebas

Ejecutar:

```powershell
python manage.py test
```

Actualmente existen 100 pruebas automatizadas para:

- Endpoints JSON públicos de categorías y juegos, filtros, búsqueda y validación de parámetros.
- Emisión y renovación de tokens JWT, credenciales incorrectas, tokens inválidos/expirados y API pública.
- Aislamiento de pedidos por usuario, creación autenticada, stock, validaciones y métodos de escritura rechazados.
- Acceso de superusuario y Bodega al Admin, límites de usuarios/grupos/eliminación y actualización autorizada de stock.
- Métodos de escritura rechazados por la API.
- Registro, inicio y cierre de sesión.
- Privacidad de Mis pedidos y comprobantes.
- Asociación de pedidos al usuario autenticado.
- Conservación y acceso autorizado a pedidos históricos.
- Validaciones del formulario.
- Límites de cantidad.
- Correo y teléfono.
- Juegos agotados o no disponibles.
- Creación de pedidos.
- Descuento de stock.
- Código único.
- Redirección al comprobante.
- Prevención de duplicados.
- Respuestas 404.
- Configuración de seguridad por entorno, rechazo de hosts no permitidos y requisitos de producción.
- Inicialización no destructiva del volumen Railway, persistencia de SQLite/imágenes, proxy HTTPS y publicación segura de medios.

## Git

El proyecto se desarrolló mediante commits pequeños y progresivos, separando la configuración inicial, los modelos, la administración, los permisos, el catálogo público, los datos de demostración y el flujo de pedidos.

## Autor

Brandon Jorquera  
Estudiante de Ingeniería en Informática
