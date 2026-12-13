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
- PyJWT 2.15.1
- SQLite
- HTML5
- CSS3
- Pillow
- Git

## Estructura principal

- `tienda_juegos/`: configuración, URLs y archivos de entrada del proyecto Django.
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

La autenticación JWT se limita a la API; el inicio de sesión HTML continúa usando sesiones Django. Los endpoints del catálogo siguen siendo públicos y no se implementa todavía una API privada de pedidos.

- `POST /api/token/`: recibe `username` y `password`; devuelve `access` y `refresh`.
- `POST /api/token/refresh/`: recibe `refresh`; devuelve un nuevo `access`.
- Access token: expira en **15 minutos**.
- Refresh token: expira en **1 día**.

Para una API que requiera autenticación, el access token se envía en el encabezado `Authorization: Bearer <access>`. No se guarda ningún token en el proyecto ni se inserta en páginas HTML. Los tokens se firman con la `SECRET_KEY` de Django; configura `DJANGO_SECRET_KEY` desde una variable de entorno estable y privada. No se instaló la aplicación de blacklist, por lo que esta etapa no requiere migraciones.

Se fijó Simple JWT 5.5.1, cuyos requisitos publicados admiten Django ≥4.2, DRF ≥3.14 y Python ≥3.9. Sus clasificadores publicados llegan a Django 5.2 y Python 3.13; el proyecto usa Django 6.1.3 y Python 3.15.2, combinación fuera de esos clasificadores que se verificó localmente con `check` y las pruebas del proyecto.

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

## Variable de entorno opcional

Para mantener una clave estable durante el desarrollo, se puede configurar en PowerShell:

```powershell
$env:DJANGO_SECRET_KEY = "REEMPLAZAR_POR_UNA_CLAVE_LOCAL_SEGURA"
```

El valor mostrado es un ejemplo y debe reemplazarse localmente. No debe escribirse en el repositorio. Si no se configura, Django genera una clave temporal adecuada para la demostración local. En producción siempre debe configurarse una variable privada y estable.

## Datos incluidos

- 3 categorías.
- 6 juegos de demostración.
- 4 pedidos de demostración.
- Un juego agotado.
- Un juego no disponible.
- Portadas finales de las cajas almacenadas localmente.

## Usuarios y permisos

- Existe un superusuario llamado `admin`.
- Existe un usuario de personal llamado `bodega`.
- `bodega` pertenece al grupo `Bodega`.
- `bodega` tiene permisos limitados sobre categorías, juegos y pedidos.
- Las contraseñas no se incluyen en el repositorio ni en esta documentación.

## Pruebas

Ejecutar:

```powershell
python manage.py test
```

Actualmente existen 64 pruebas automatizadas para:

- Endpoints JSON públicos de categorías y juegos, filtros, búsqueda y validación de parámetros.
- Emisión y renovación de tokens JWT, credenciales incorrectas, tokens inválidos/expirados y API pública.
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

## Git

El proyecto se desarrolló mediante commits pequeños y progresivos, separando la configuración inicial, los modelos, la administración, los permisos, el catálogo público, los datos de demostración y el flujo de pedidos.

## Autor

Brandon Jorquera  
Estudiante de Ingeniería en Informática
