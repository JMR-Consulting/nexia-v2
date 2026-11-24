# Manual de instalación · NEX.IA v2 (fase 2)

## 1. Requisitos
PostgreSQL 16, Python 3.12 y Node 22, o bien Docker con Compose.

## 2. Con Docker
1. `cp .env.example .env` y cambie las dos claves. El archivo `.env` no se versiona.
2. `docker compose up --build`. El servicio `migrar` ejecuta Alembic y fija la clave de `nexia_app`; luego arranca `api` en el puerto 8000.
3. Configure la empresa (§4).

Estado: los archivos están escritos, pero no se han ejecutado en el entorno de desarrollo porque no tiene demonio Docker. Verifíquelos en el primer equipo que lo tenga.

## 3. Sin Docker
```bash
cd backend && pip install -r requirements.txt
NEXIA_MIGRACION_URL=postgresql://postgres:<clave>@localhost/nexia \
NEXIA_APP_CLAVE=<clave app> bash scripts/preparar_bd.sh
cd ../frontend && npm ci && npm run build
cd ../backend && NEXIA_DATABASE_URL=postgresql+psycopg2://nexia_app:<clave app>@localhost/nexia \
uvicorn app.main:app --port 8000
```
Abra http://localhost:8000. Las variables se pasan en la misma línea del comando: no use `export`.

## 4. Configurar una empresa
```python
from scripts.configurar_empresa import configurar
# conexión de administrador (psycopg2) → configurar(conn, ruc, razon_social, correo_admin, clave_admin,
#   nombre_admin, correo_supervisor, clave_supervisor, edicion='contable', anio=2026)
```
Crea los roles administrador, contador, supervisor y consulta, los usuarios, los módulos de la edición, el plan de referencia, 12 periodos, los centros ADM, VEN y PRO, y el tipo de documento AS. El plan de referencia no está validado todavía (P-23).

## 5. Pruebas
```bash
cd backend && NEXIA_PRUEBAS_ADMIN_URL=postgresql://postgres:<clave>@localhost/postgres python -m pytest
cd docs/fase-1/pruebas_diseno && python3 pruebas_ddl_v06.py && python3 caso_integral_v06.py
```
Las pruebas crean y borran su propia base (`nexia_pruebas_fase2`, `nx06_pruebas`, `nx06_caso`).
