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

## 6. Windows 10/11

Estado: los pasos y el guion `preparar_bd.ps1` están escritos para Windows, pero **no se han ejecutado en un equipo Windows**: el entorno de desarrollo es Linux. La primera instalación en Windows debe registrarse en la bitácora.

1. Instale:
   - PostgreSQL 16 (instalador de EDB). Anote la clave de `postgres` y agregue `C:\Program Files\PostgreSQL\16\bin` al PATH.
   - Python 3.13 o 3.14 con «Windows installer (64-bit)», marcando «Add python.exe to PATH».
   - Node.js 22 LTS.
   - Git.
2. Cree la base: `psql -U postgres -c "CREATE DATABASE nexia"`.
3. En PowerShell, desde la carpeta del repositorio:
   ```powershell
   cd backend
   python -m pip install -r requirements.txt
   powershell -ExecutionPolicy Bypass -File scripts\preparar_bd.ps1 -Base nexia
   cd ..\frontend; npm ci; npm run build; cd ..\backend
   ```
   El guion pide las claves por teclado y borra las variables al terminar.
4. Configure una empresa (§4) con `python` y una conexión de administrador.
5. Arranque la API en esa misma ventana:
   ```powershell
   $env:NEXIA_DATABASE_URL = "postgresql+psycopg2://nexia_app:<clave de nexia_app>@localhost/nexia"
   python -m uvicorn app.main:app --port 8000
   ```
   Al cerrar la ventana la variable desaparece; no la guarde en las variables del sistema.
6. Abra http://localhost:8000.

## 7. Respaldo y restauración

```bash
NEXIA_RESPALDO_URL=postgresql://postgres:<clave>@localhost/nexia python scripts/respaldo.py respaldar nexia_2026-11-24.dump
NEXIA_RESPALDO_URL=postgresql://postgres:<clave>@localhost/postgres python scripts/respaldo.py restaurar nexia_2026-11-24.dump nexia_restaurada
```

En PowerShell: `$env:NEXIA_RESPALDO_URL = "…"`, luego el mismo comando, y después `Remove-Item Env:NEXIA_RESPALDO_URL`.

El respaldo usa el formato custom de `pg_dump`, que incluye datos, funciones, triggers, políticas RLS, dueños y privilegios. Los roles son del servidor: en un servidor nuevo deben existir antes de restaurar, y se crean ejecutando una vez la migración sobre una base vacía.

La prueba `tests/modulos/test_respaldo_restauracion.py` respalda una base con datos, la restaura en otra y comprueba que sean iguales en cuatro aspectos:
- filas de todas las tablas;
- RLS forzada, políticas y triggers;
- dueños de las funciones SECURITY DEFINER y privilegios de `nexia_app`;
- líneas de los asientos y auditoría.

