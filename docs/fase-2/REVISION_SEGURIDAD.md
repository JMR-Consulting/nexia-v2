# Revisión de seguridad antes de salir a internet · 18/12/2026

API local sobre la base de la prueba de volumen, en modo producción y en modo prueba. Se recorrieron las 435 operaciones de la API (337 rutas) con tres identidades hostiles: sin sesión, usuario de la empresa sin ningún permiso y administrador de otra empresa usando los identificadores de la víctima. A eso se sumaron la revisión del código, las dependencias y el frontend. El guion del barrido está en `prueba_volumen/atacar.py`.

## Hallazgos corregidos (D-228)

| # | Gravedad | Hallazgo | Corrección | Prueba |
|---|---|---|---|---|
| 1 | **Crítica** | La ruta que sirve la interfaz web devolvía cualquier archivo del servidor sin sesión: `GET //etc/passwd` respondía el archivo. En Railway expone el código, los respaldos en disco y la configuración | Solo se sirven archivos dentro de la carpeta de la interfaz (ruta real resuelta); una ruta `/api/...` inexistente responde 404 | test_get_interfaz_web (4) |
| 2 | Alta | El tope de 5 intentos de clave por minuto se esquivaba cambiando la cabecera `X-Forwarded-For` (12 intentos seguidos sin bloqueo) | Tope adicional por correo, 10 por minuto, sea cual sea la IP | test_post_auth_login (1) |
| 3 | Media | Un texto que empieza con «=» (razón social, glosa) se exportaba a Excel como fórmula activa (inyección de fórmulas) | Todo texto se guarda como texto en el Excel exportado | test_exportar (1) |
| 4 | Media | El ingreso tardaba 50 ms menos con un correo inexistente: el tiempo revelaba qué correos existen | Con correo inexistente también se calcula el hash (258 ms contra 260 ms); migración 0100 | medición |
| 5 | Media | Sin tope del tamaño de la petición: un envío de gigabytes llenaba memoria o disco. La importación de activos leía el archivo entero antes de medirlo | Tope de 25 MB por petición (413) y lectura acotada en la importación | test_post_sire_propuestas_archivo (1) |
| 6 | Baja | La cabecera `server: uvicorn` revelaba el servidor | Se quita en el arranque de la nube | — |

## Lo que resistió

| Control | Resultado |
|---|---|
| Sin sesión | Todas las operaciones responden 401, salvo `/api/salud` y el ingreso |
| Otra empresa con los identificadores de la víctima | 0 datos de la víctima en las respuestas, 0 errores 500, 0 registros guardados con referencias a la otra empresa (RLS forzada en 243 tablas) |
| Usuario sin permisos | 213 operaciones responden 403; ninguna escritura se completó; solo las consultas abiertas por diseño (P-105) |
| Sesión | Token aleatorio de 256 bits guardado solo como huella SHA-256; vence a las 12 h; se revoca al cerrar sesión o al desactivar al usuario |
| Claves | bcrypt; mínimo de 10 caracteres al crear usuarios |
| Cabeceras | CSP sin scripts externos, HSTS, X-Frame-Options DENY, nosniff, no-store en la API; documentación de la API apagada en producción; CORS cerrado |
| SQL | Solo parametrizado; las f-strings arman listas de columnas fijas, nunca datos del usuario |
| Archivos subidos | Tipo reconocido por el contenido, nombre sin ruta, tamaño acotado |
| Frontend | Sin `innerHTML` ni `eval`; el token vive en la pestaña y se borra al cerrarla |
| Dependencias | pip-audit y npm audit: 0 vulnerabilidades conocidas |

## Decisiones (P-105 y P-106, cerradas el 18/12 en D-229)

- **Lectura sin permiso (P-105).** Por diseño (D-146 y siguientes), cualquier usuario de la empresa puede consultar sin permiso explícito: 54 consultas, entre ellas planillas y remuneraciones, usuarios y roles, auditoría, asientos, PLE y terceros. Para un piloto con pocos usuarios de confianza es aceptable. Con personal de almacén o de planta, conviene exigir permiso de lectura al menos en planillas, seguridad y auditoría. Es un cambio de roles: lo decide la dirección.
- **Cambio de clave (P-106).** El usuario no puede cambiar su propia clave ni el administrador restablecerla; hoy se hace en la base. Hace falta antes de entregar cuentas a terceros.

## Observaciones sin cambio

- La cabecera `X-Forwarded-For` se acepta de cualquier origen (`--forwarded-allow-ips '*'`): la IP que se registra puede ser falsa. El tope por correo ya no depende de ella. Al contratar Railway, conviene fijar el rango de su proxy.
- Un error de datos de la base devuelve parte del mensaje de PostgreSQL (nombre de la restricción). No expone datos, solo la estructura.

**Resuelto en D-229:** planillas y auditoría exigen su permiso de consulta; usuarios y roles, el de seguridad. Cada usuario cambia su clave y el administrador la restablece, salvo a quien también entra a otra empresa.

# Segunda revisión con todos los módulos · 24/12/2026 (D-245)

API local en modo producción sobre las siete empresas de demostración (estudio contable, distribuidora, taller de confección, textil, manufactura, comercial y exportación, agroexportación), con sus datos de todos los módulos. Guion: `prueba_volumen/atacar_modulos.py`. Una fuga es cualquier identificador o RUC de una víctima en una respuesta exitosa que no estaba en la propia petición; se buscaron los 15,725 identificadores de las víctimas en 85 tablas con empresa.

| Identidad | Operaciones | Resultado |
|---|---:|---|
| Sin sesión | 445 | 444 responden 401; solo `/api/salud` responde 200 |
| Administrador de otra empresa (Enterprise, todos los módulos) con identificadores reales de las víctimas | 445 | **0 fugas**, 0 errores 500. Responde 404, 422 o 409 con lo ajeno; los 104 «200» y 16 «201» son de su propia empresa |
| Usuario de la distribuidora sin ningún permiso | 445 | 250 responden 403; 39 consultas abiertas de su propia empresa por diseño (P-105, ya acotadas en D-229); ninguna escritura |
| Datos de las víctimas antes y después del barrido | 85 tablas | Idénticos (conteo y huella de cada fila): ninguna escritura cruzada ni sin permiso |
| Dependencias | — | npm audit: 0. pip-audit: 1 en Pillow (CVE-2026-137940, ImageMath con TIFF manipulado, aún sin versión corregida); Pillow llega por reportlab y NEX.IA no usa ImageMath ni abre TIFF: sin exposición. Revisar cuando salga la corrección |

Observación sin cambio: `POST /api/sire/propuestas` responde 502 cuando SUNAT no es alcanzable (en la prueba, la red no permite salir a SUNAT). Es la respuesta correcta para un servicio externo caído.

**Veredicto:** los módulos agregados después de la primera revisión (compras con orden, almacén, confección, textil, manufactura, comercial, agro, activo fijo, transporte, estudio) mantienen el aislamiento entre empresas y los permisos. No se encontró nada que corregir.
