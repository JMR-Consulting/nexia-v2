# Despliegue de NEX.IA v2 en Railway (prueba en línea con JMR Consulting)

Imagen única (`Dockerfile`): API + interfaz. Al arrancar, `backend/scripts/arranque_nube.py` aplica las migraciones,
habilita `nexia_app`, crea la empresa inicial la primera vez, completa la configuración contable y mantiene el padrón
de SUNAT del día (revisa cada hora). `railway.json` fija la construcción con Dockerfile y el chequeo `/api/salud`.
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
NEXIA_CLAVE_CIFRADO=<48 caracteres al azar; cifra las credenciales SIRE (D-106). No cambiarla después: las credenciales guardadas dejarían de leerse>
NEXIA_EMPRESA_RUC=20608231359
NEXIA_EMPRESA_RAZON=JMR CONSULTING ASSOCIATION S.A.C.
NEXIA_ADMIN_CORREO=<correo de Pablo>
NEXIA_ADMIN_CLAVE=<clave de 10+ caracteres>
NEXIA_ENTORNO=produccion
```

Opcionales: `NEXIA_SUPERVISOR_CORREO`, `NEXIA_SUPERVISOR_CLAVE`, `NEXIA_EDICION` (contable), `NEXIA_PADRON_SUNAT=no` para no cargar el padrón.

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
| Pérdida de datos | respaldos de la base (Railway Backups) antes de cargar datos reales |
| Credenciales | solo en el panel de Railway; el rol de la API es `nexia_app`, sin permisos de dueño |
