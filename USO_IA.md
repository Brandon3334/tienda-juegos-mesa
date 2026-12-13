# Registro de uso de inteligencia artificial

## Herramientas utilizadas

- Microsoft Copilot.
- GitHub Copilot integrado en Visual Studio Code.

## Forma de trabajo

La inteligencia artificial se utilizó por etapas:

1. Análisis de la pauta.
2. Preparación del entorno.
3. Creación inicial de Django.
4. Definición de modelos y migraciones.
5. Configuración del panel administrativo.
6. Configuración de usuarios, grupo y permisos.
7. Implementación del catálogo.
8. Creación de datos e imágenes provisionales para las pruebas.
9. Implementación del flujo de pedidos.
10. Escritura y ejecución de pruebas.
11. Registro de usuarios e inicio y cierre de sesión.
12. Asociación de pedidos a usuarios autenticados y migración segura.
13. Sección Mis pedidos y protección de comprobantes por propietario.
14. API REST pública de solo lectura para categorías y juegos.
15. Filtros combinables y búsqueda por nombre en el listado público de juegos.
16. Validación de parámetros de consulta, pruebas de errores HTTP 400 y documentación.
17. Autenticación JWT para la API con Simple JWT.
18. Pruebas de emisión, expiración, renovación y compatibilidad con las sesiones Django.
19. API privada de pedidos protegida por JWT y filtrada por propietario.
20. Extracción del servicio transaccional de compra para reutilizar validaciones y stock entre HTML y API.
21. Pruebas de privacidad, sobrestock, rollback y conservación de pedidos históricos.
22. Revisión de permisos efectivos del superusuario y del grupo Bodega.
23. Pruebas de acceso al Admin, límites de privilegios y cambios autorizados de stock.
24. Documentación y revisión final.
25. Configuración de seguridad por variables de entorno para desarrollo y producción.
26. Validación de claves, hosts, orígenes CSRF, cookies seguras, HTTPS, HSTS y archivos estáticos.
27. Configuración SMTP opcional de producción mediante variables de entorno, manteniendo el backend de consola local.
28. Pruebas de configuración, comprobaciones de despliegue y documentación de las limitaciones pendientes antes de desplegar.
29. Preparación de Gunicorn y WhiteNoise para ejecutar Django y servir estáticos en Railway.
30. Configuración del proxy HTTPS confiable y el puerto proporcionado por Railway.
31. Separación de SQLite y archivos multimedia del checkout mediante un volumen persistente.
32. Inicialización idempotente que copia la base y las imágenes existentes solo al preparar el volumen, sin sobrescribir datos guardados.
33. Publicación de medios limitada a imágenes existentes bajo `MEDIA_ROOT`, con validación de ruta.
34. Pruebas de persistencia, no sobrescritura, rutas de medios y encabezado HTTPS, sin crear el servicio ni desplegar.
35. Configuración del backend Dummy cuando no hay SMTP y uso de los ajustes estándar SMTP de Django cuando se define un host.

El proyecto no se construyó completo de una sola vez. Cada etapa fue comprobada antes de continuar y se realizaron commits después de cada avance estable. Los resultados se probaron manualmente y los errores se analizaron antes de realizar modificaciones.

El estudiante revisó el funcionamiento de las funcionalidades. Las contraseñas se ingresaron manualmente y no fueron compartidas con la inteligencia artificial.

## Ejemplos de prompts utilizados

- Comprobar Python, pip y Git antes de crear el proyecto.
- Crear los modelos Categoria, Juego y Pedido sin adelantar vistas.
- Configurar Django Admin con columnas, filtros y búsquedas.
- Crear el grupo Bodega con permisos restringidos.
- Implementar el catálogo público con búsqueda y categoría combinables.
- Implementar pedidos utilizando `transaction.atomic` y `select_for_update`.
- Crear pruebas para validar cantidades, stock y comprobantes.
- Comprobar que recargar el comprobante no duplique el pedido.
- Implementar registro y autenticación con las herramientas de Django.
- Proteger el cierre de sesión mediante POST y CSRF.
- Asociar cada pedido al usuario autenticado sin aceptar un propietario enviado por el cliente.
- Crear una migración que conserve los pedidos históricos sin atribuirlos a usuarios desconocidos.
- Crear Mis pedidos filtrado por usuario y proteger los comprobantes ajenos con respuestas 404.
- Mantener acceso a comprobantes históricos solo para personal con permiso existente de consulta de pedidos.
- Crear endpoints JSON de solo lectura para categorías y juegos, sin serializar pedidos ni usuarios.
- Incorporar filtros combinables por categoría, disponibilidad y rango de precios, junto con búsqueda de nombre sin distinguir mayúsculas, validando consultas inválidas.
- Configurar JWT para la API con access y refresh tokens, manteniendo separada la autenticación HTML con sesiones Django.
- Implementar endpoints privados de pedidos que filtren por el usuario autenticado y asignen el propietario exclusivamente desde el token.
- Reutilizar la lógica de compra del catálogo HTML mediante un servicio compartido y una actualización condicional de stock dentro de una transacción atómica.
- Verificar los permisos existentes de Django Admin y probar acceso de superusuario, Bodega y clientes sin cambiar asignaciones que ya cumplen los requisitos.
- Configurar seguridad de despliegue por entorno, exigir clave y hosts en producción, activar cookies Secure/HTTPS/HSTS y preparar SMTP opcional y archivos estáticos sin desplegar.
- Preparar Gunicorn, WhiteNoise, volumen persistente y proxy HTTPS para Railway sin crear servicios ni publicar la aplicación.

## Código generado o apoyado por IA

La inteligencia artificial apoyó la creación o revisión de:

- Configuración inicial de Django.
- Modelos.
- Administración.
- Formularios.
- Vistas.
- URLs.
- Plantillas.
- CSS.
- Pruebas automatizadas.
- Comandos Git.
- Documentación.

## Validaciones realizadas por el estudiante

- Ejecución de `python manage.py check`.
- Ejecución de `python manage.py test`.
- Comprobación visual del catálogo.
- Comprobación de búsqueda y filtros.
- Comprobación de detalles y respuestas 404.
- Pruebas de admin y bodega.
- Pruebas de validación del pedido.
- Verificación del descuento de stock.
- Recarga del comprobante con F5.
- Pruebas de registro, autenticación, cierre de sesión y protección CSRF.
- Pruebas de compra autenticada, rechazo de visitantes y asociación del propietario.
- Comprobación de que la migración conserva los pedidos existentes y el stock.
- Pruebas de aislamiento entre usuarios, comprobantes privados y acceso de Bodega a pedidos históricos.
- Comprobación de que los cuatro pedidos históricos sin propietario no se exponen a usuarios regulares.
- Pruebas de endpoints API públicos, formato JSON, respuestas 404 y rechazo de métodos de escritura.
- Pruebas de filtros API individuales y combinados, búsqueda case-insensitive, parámetros inválidos, categoría inexistente y búsquedas sin resultados.
- Pruebas de autenticación y renovación JWT, rechazo de credenciales/tokens inválidos o expirados, acceso público al catálogo y continuidad del inicio de sesión tradicional.
- Pruebas de aislamiento de pedidos por usuario, compras JWT, rechazo de propietario enviado por el cliente, validación de stock/cantidad, rollback transaccional y exclusión de pedidos históricos.
- Pruebas de permisos efectivos en el Admin, edición autorizada de stock, rechazo de administración de usuarios/grupos y eliminación de pedidos por Bodega, y acceso denegado a clientes normales.
- Comprobación del historial Git.
- Pruebas de configuración aislada de desarrollo y producción, claves obligatorias, hosts y orígenes inválidos, cookies seguras, descarte de correo sin SMTP, configuración SMTP y rechazo de encabezados Host no autorizados.
- Ejecución de `python manage.py check --deploy` y validación de recolección estática sin escritura.
- Revisión de `.gitignore` para confirmar que `.env` y `staticfiles/` no se versionan.
- Pruebas unitarias de copia inicial de datos, no sobrescritura del volumen, rechazo de rutas inseguras y reconocimiento del proxy HTTPS.
- Ejecución de comprobaciones Django y recolección de archivos estáticos para la configuración Railway.

## Limitaciones y decisiones

- Durante las pruebas se generaron imágenes provisionales localmente con Pillow.
- Posteriormente, esas imágenes fueron sustituidas manualmente por portadas adecuadas de las cajas para la presentación final.
- La lógica esencial no depende de JavaScript.
- La generación del código utiliza `secrets`.
- El control de stock utiliza transacciones.
- Las pruebas utilizan una base de datos temporal independiente.
- Los ajustes de producción requieren variables privadas del entorno; no se incorporan claves ni credenciales al repositorio.
- HSTS para subdominios y preload permanece desactivado hasta verificar HTTPS para todos los subdominios y la elegibilidad del dominio.
- Railway aún no se ha configurado ni desplegado; las variables privadas, el volumen y el hostname se deben crear desde el panel después de autorización.

## Responsabilidad

El estudiante revisó, ejecutó y comprobó el código generado o sugerido por las herramientas de inteligencia artificial y asume la responsabilidad sobre la entrega final.
