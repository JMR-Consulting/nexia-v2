# Despliegue de NEX.IA v2 en Railway (prueba en línea con JMR Consulting)

Imagen única (`Dockerfile`): API + interfaz. Al arrancar, `backend/scripts/arranque_nube.py` aplica las migraciones,
habilita `nexia_app`, crea la empresa inicial la primera vez, completa la configuración contable y mantiene el padrón
de SUNAT del día (revisa cada hora). `railway.json` solo fija la construcción con Dockerfile, porque se aplica a todos los servicios del repositorio; cada servicio fija lo suyo en el panel: NEX.IA, Healthcheck Path `/api/salud` y reinicio On Failure; el respaldo, su Dockerfile por variable y su horario (§5).
La CI construye la imagen y prueba el arranque completo en cada push (trabajo `imagen`).

## 1. Lo que hace Pablo (cuenta y pagos a nombre de JMR)

| Paso | Acción |
|---|---|
| 1 | railway.com → iniciar sesión con la cuenta de GitHub dueña de JMR-Consulting |
| 2 | Plan Hobby con la tarjeta de JMR; fijar un tope de gasto mensual (Usage limits) |
| 3 | New Project → Deploy from GitHub repo → autorizar solo `JMR-Consulting/nexia-v2`; rama `fase2-culminacion` (luego `main`) |
| 4 | En el mismo proyecto: New → Database → PostgreSQL |

## 2. Variables del servicio NEX.IA (Variables → Raw editor)

Las claves las escribe Pablo en el panel; no van al chat ni al repositorio.

```
DATABASE_URL=${{Postgres.DATABASE_URL}}
NEXIA_APP_CLAVE=<40 caracteres al azar; botón "Generate" de Railway>
NEXIA_CLAVE_CIFRADO=<48 caracteres al azar; cifra las credenciales SIRE (D-106) y el certificado digital y la clave de emisión electrónica (D-194). No cambiarla después: lo guardado dejaría de leerse>
NEXIA_EMPRESA_RUC=20608231359
NEXIA_EMPRESA_RAZON=JMR CONSULTING ASSOCIATION S.A.C.
NEXIA_ADMIN_CORREO=<correo de Pablo>
NEXIA_ADMIN_CLAVE=<clave de 10+ caracteres>
NEXIA_ENTORNO=produccion
```

Opcionales: `NEXIA_SUPERVISOR_CORREO`, `NEXIA_SUPERVISOR_CLAVE`, `NEXIA_EDICION` (contable), `NEXIA_ES_ESTUDIO=si` si la empresa es un estudio contable (activa Estudio contable; D-230), `NEXIA_PADRON_SUNAT=no` para no cargar el padrón.

## 3. Publicar y verificar

| Paso | Resultado esperado |
|---|---|
| Settings → Networking → Generate Domain | dirección `https://….up.railway.app` |
| Deploy Logs | `aplicando migraciones`, `empresa 20608231359 creada`, `NEX.IA en el puerto …` |
| Abrir la dirección | pantalla de ingreso; entrar con el correo y la clave del paso 2 |
| Tras el primer ingreso | borrar `NEXIA_ADMIN_CLAVE` y `NEXIA_SUPERVISOR_CLAVE` del panel |
| Padrón de SUNAT | en los logs: `Padrón de SUNAT actualizado: … contribuyentes` (unos minutos; ocupa ≈ 2 GB en la base) |

## 4. Riesgos y controles

| Riesgo | Control |
|---|---|
| Cobro por consumo variable | tope de gasto en la cuenta; revisar el consumo la primera semana |
| Pérdida de datos | servicio de respaldo diario fuera del servidor (§5) y, en plan Pro, respaldos del volumen de Railway; simulacro de restauración mensual |
| Credenciales | solo en el panel de Railway; el rol de la API es `nexia_app`, sin permisos de dueño |

## 5. Respaldos (D-118)

Según el soporte de Railway (foro oficial, 2026), el plan Hobby no incluye respaldos del volumen ni recuperación a un punto en
el tiempo; el plan Pro sí. Por eso NEX.IA trae su propio respaldo lógico fuera del servidor, que sirve en cualquier plan.

| Paso | Acción |
|---|---|
| 1 | En el proyecto: New → Bucket (almacenamiento de Railway compatible con S3) o una cubeta S3 externa |
| 2 | New → Empty Service «respaldo» → Settings → Source: el mismo repositorio y la misma rama; Builder Dockerfile; variable `RAILWAY_DOCKERFILE_PATH=Dockerfile.respaldo` (lo que fija el panel no lo pisa `railway.json`, que solo indica el constructor); `PG_MAYOR` = versión mayor del Postgres del proyecto si no es 18 |
| 3 | Variables, todas como referencias (ninguna clave se copia): `DATABASE_URL=${{Postgres.DATABASE_URL}}`, `NEXIA_RESPALDO_DESTINO=s3://${{<bucket>.BUCKET}}/nexia`, `AWS_ENDPOINT_URL=${{<bucket>.ENDPOINT}}`, `AWS_DEFAULT_REGION=${{<bucket>.REGION}}`, `AWS_ACCESS_KEY_ID=${{<bucket>.ACCESS_KEY_ID}}`, `AWS_SECRET_ACCESS_KEY=${{<bucket>.SECRET_ACCESS_KEY}}`, `NEXIA_RESPALDO_DIAS=30` |
| 4 | Settings → Cron Schedule `0 8 * * *` (03:00 de Lima; Railway usa UTC); región la misma de la base; un servicio con horario no se reinicia |
| 5 | Una vez al mes (y antes de cargar datos reales): Settings → Custom Start Command `python3 scripts/respaldo_nube.py simulacro` → Deploy → Cron Runs → Run now; al terminar, devolver el comando a `python3 scripts/respaldo_nube.py respaldar` y Deploy; debe terminar con `"correcto": true` e informa el tiempo de recuperación y la antigüedad del respaldo |

Cada respaldo es un `pg_dump` en formato custom con su huella SHA-256; se borran los de más de 30 días. La CI construye esta imagen y
prueba respaldo y simulacro en cada cambio.

## 6. Registro técnico y cabeceras de seguridad (D-118)

| Tema | Comportamiento |
|---|---|
| Registro | Una línea JSON por petición a /api en Deploy Logs: fecha, id de petición, método, ruta sin parámetros, estado, milisegundos e IP. Nunca cuerpos, tokens, correos ni claves. Errores imprevistos con su traza y el mismo id |
| Id de petición | Cabecera `X-Peticion-Id` en cada respuesta: cuando un usuario reporta un error, con ese id se ubica la línea |
| Cabeceras | CSP restrictiva, X-Frame-Options DENY, nosniff, Referrer-Policy no-referrer; con `NEXIA_ENTORNO=produccion` además HSTS y sin /api/docs |
| Límite de ingreso | 5 intentos por minuto por IP y correo, guardados en la base (sirve con varias réplicas y tras reinicios) |

## 7. Roles del taller (D-118)

| Rol | Puede |
|---|---|
| jefe_taller | Órdenes de servicio, recepciones, tramos y tickets, devolución de avíos, cupones, horas y calidad |
| digitador | Solo cupones, horas y calidad |

## 8. Tasas AFP de la SBS (D-129)

Tarea programada mensual (por ejemplo, el día 10 a las 06:00) con la misma imagen del backend:

    python scripts/actualizar_tasas_afp.py

Variables: `NEXIA_MIGRACION_URL` (usuario dueño de las tablas). Agrega, en cada empresa con Planillas, las tasas del mes de devengue que publica la SBS (comisión sobre flujo, prima de seguros y remuneración máxima asegurable); no cambia las que ya existen. Si la página de la SBS cambia de forma, la tarea termina con error y el registro dice qué fila faltó; el contador puede cargar las tasas a mano en Planillas › Parámetros. La primera corrida en el servidor debe revisarse contra la página de la SBS (desde el entorno de desarrollo la página no fue accesible).

## 9. Correo de avisos de contratos (D-132)

Cuenta de alertas de JMR (D-173, Pablo 03/12): una cuenta nueva del dominio jmrconsulting.org que se llame «alerta» (no «administración»), por ejemplo `alerta@jmrconsulting.org` con el nombre «Alerta JMR». La crea y entrega Pablo; sus datos van solo en las variables del servicio, nunca en el repositorio:
`NEXIA_SMTP_HOST`, `NEXIA_SMTP_PUERTO` (587 con STARTTLS o 465 con SSL), `NEXIA_SMTP_USUARIO`, `NEXIA_SMTP_CLAVE`, `NEXIA_SMTP_REMITENTE` (`Alerta JMR <alerta@jmrconsulting.org>`).

Tarea programada diaria (por ejemplo, a las 07:00) con la misma imagen del backend:

    python scripts/enviar_avisos_contratos.py

Variables: `NEXIA_MIGRACION_URL` y las del correo. Envía a los correos del perfil laboral de cada empresa con Planillas los avisos nuevos (por vencer, vencidos, sin presentar a la AAT, fin del periodo de prueba, tope de cinco años); cada aviso sale una sola vez. El vencimiento del contrato se avisa dos veces: faltando 3 días y, si no se atendió (sin prórroga ni cese), el mismo día con el asunto «ALERTA» (D-173). Si el envío falla, la tarea termina con error y esa empresa queda para la corrida siguiente.

### 9.1 Avisos del Estudio contable por correo y WhatsApp (D-256)

Tarea programada diaria con la misma imagen del backend (por ejemplo, a las 07:10):

    python scripts/enviar_avisos_estudio.py

Variables: `NEXIA_MIGRACION_URL`, las del correo (§9) y las de WhatsApp de NEX.IA (P-103: un solo número para todos los estudios), que van solo en las variables del servicio: `NEXIA_WA_TOKEN` (token permanente de un usuario del sistema de la cuenta de WhatsApp Business de JMR), `NEXIA_WA_TELEFONO_ID` (identificador del número en WhatsApp Manager), `NEXIA_WA_PLANTILLA` (nombre de la plantilla aprobada) y, si cambian, `NEXIA_WA_IDIOMA` (es) y `NEXIA_WA_VERSION` (v26.0). Si falta un canal, la tarea lo omite y lo informa; si Meta rechaza un mensaje, ese estudio queda para la corrida siguiente.

Plantilla a registrar en WhatsApp Manager (categoría utilidad, idioma español, cuatro parámetros posicionales): nombre `nexia_vencimientos`, cuerpo «Hola {{1}}. Estudio {{2}}: tiene {{3}} declaración(es) por vencer o vencidas. La más próxima: {{4}}. Revise el panel del estudio en NEX.IA.». Ejemplos para la revisión de Meta: Ana · Estudio Contable Uno S.A.C. · 2 · Alfa S.A.C. (RUC 20600000030) · PLAME (PDT 601) 2026-10 · vence 16/11/2026 · por vencer.

## 10. Emisión electrónica (D-194)

No lleva variables nuevas: usa `NEXIA_CLAVE_CIFRADO`. Se configura por empresa en **Ventas › Emisión electrónica**, con el usuario administrador (permiso sensible `ventas.cpe.administrar`):

| # | Paso | Quién |
|---|---|---|
| 1 | Certificado digital de la empresa en .pfx o .p12 con su clave (de una entidad acreditada o el que SUNAT entrega sin costo) | Pablo |
| 2 | Para la prueba: usuario SOL secundario con perfil de emisión; dirección del ambiente de pruebas (beta) de SUNAT o la que dé la OSE (P-51, P-96) | Pablo |
| 3 | Subir el certificado y registrar dirección, usuario (sin el RUC) y clave en la pantalla; nunca por chat ni en el repositorio | Pablo o el administrador de la empresa |
| 4 | Registrar una factura de prueba con serie F001, «Electrónico» › Generar y firmar › Enviar; revisar la constancia (CDR) y descargar el XML | Melanie (validación) |
| 5 | Pasar a producción: cambiar la dirección por la de producción de SUNAT o de la OSE | Pablo |

El XML se valida contra los esquemas UBL 2.1 de OASIS antes de firmarse. Un comprobante aceptado u observado ya no se regenera; uno rechazado se corrige en la venta (con una nota o una venta nueva, según el caso) y se vuelve a generar.

## 11. Empresa de demostración (D-231)

Para mostrar NEX.IA a un prospecto sin datos de clientes: «Demostración Contable S.A.C.» (RUC inventado 20999990003) con la edición
Contable y Estudio contable, y los últimos tres meses de operación cargados por la API (ventas, compras, cobros, pagos, activos fijos,
guías, un requerimiento de SUNAT y la cartera del estudio). Vive en la misma base que los clientes, aislada por la seguridad por empresa.

| Paso | Acción |
|---|---|
| 1 | En Railway, consola del servicio NEX.IA (`railway ssh`) |
| 2 | `NEXIA_DEMO_CLAVE='<clave de 10+ caracteres>' python backend/scripts/demo_empresa.py` (la clave la escribe Pablo; no va al chat ni al repositorio) |
| 3 | Ingresar con `demo@nexia.pe` y esa clave. El guion no carga dos veces la misma empresa; los movimientos quedan con las fechas del día de la carga |

## 12. Lista para salir en línea

| Control | Cómo se verifica | Estado |
|---|---|---|
| Imagen que migra, configura la empresa y responde | Trabajo «imagen» de la CI en cada cambio | Listo |
| Respaldo diario fuera del servidor y simulacro de restauración | Trabajo «imagen» de la CI (respaldar y simulacro) y §5 | Programado en Railway (30/12); primer respaldo y simulacro correctos |
| Cabeceras de seguridad y registro técnico | CI (X-Frame-Options, CSP) y §6 | Listo |
| Cuenta y plan de Railway | P-52, P-68 | Proyecto en línea en prueba gratuita (30/12); falta pasar a Hobby con tope de gasto |
| Correo de avisos | P-74 y §9 | Espera a Pablo |
| WhatsApp de avisos del estudio | P-103 y §9.1 | Espera a Pablo: cuenta de WhatsApp Business de JMR, número y plantilla aprobada |
| Emisión electrónica | P-51, P-96 y §10 | Programada; espera certificado y proveedor |
| SIRE | P-56, P-59 | Programado; espera credenciales |

## 13. Registro del despliegue de prueba (30/12/2026)

| Elemento | Estado |
|---|---|
| Proyecto | Cuenta de Railway de Pablo (prueba gratuita), región US East; rama `fase2-culminacion` con «Wait for CI» |
| Servicio NEX.IA | Migraciones aplicadas, empresa 20608231359 creada, Pablo ingresó; `NEXIA_ADMIN_CLAVE` borrada del panel tras el primer ingreso |
| Padrón de SUNAT | Apagado (`NEXIA_PADRON_SUNAT=no`) mientras dure la prueba gratuita |
| Base | PostgreSQL 18 de Railway |
| Respaldo | Bucket de Railway (EU West) y servicio «respaldo» (US East) con horario diario 03:00 de Lima, variables por referencia. Primer respaldo: 1.9 MB en 2.8 s |
| Simulacro | `correcto: true`, 304 tablas restauradas, ninguna faltante, 24.4 s de recuperación, respaldo de 0 horas |
| Pendiente | Plan Hobby con tope de gasto antes de datos reales (P-68); próximo simulacro en enero |
