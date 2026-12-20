"""Bases de demostración para los pantallazos de los manuales por sector (MAN-NX-12 a 18).

Uso, desde docs/manuales/sectores:  NEXIA_PRUEBAS_ADMIN_URL=postgresql://postgres:…@127.0.0.1/postgres  NEXIA_APP_CLAVE=…  python cargar.py <base> <escenario>
Crea la base, la migra y carga el escenario (esc_*.py) por la API con los ayudantes de las pruebas de integración, como un usuario. Cambia los RUC
de los terceros por RUC ficticios del rango 2099999… y deja el correo y la clave del administrador en /tmp/man_<base>.json. Solo para un entorno local.
"""
import os, sys, subprocess, json
db, esc = sys.argv[1], sys.argv[2]
A = os.environ['NEXIA_PRUEBAS_ADMIN_URL'].rsplit('/', 1)[0]
url = f'{A}/{db}'
B = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..', 'backend'))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.chdir(B); sys.path.insert(0, B)
if '--sin-crear' not in sys.argv:
    subprocess.run(['psql', f'{A}/postgres', '-qc', f'DROP DATABASE IF EXISTS {db}', '-qc', f'CREATE DATABASE {db}'], check=True)
    subprocess.run([sys.executable, '-m', 'alembic', 'upgrade', 'head'], env={**os.environ, 'NEXIA_MIGRACION_URL': url}, check=True, capture_output=True)
    subprocess.run(['psql', f'{A}/postgres', '-qc', f"ALTER ROLE nexia_app LOGIN PASSWORD '{os.environ['NEXIA_APP_CLAVE']}'"], check=True)
os.environ.update(NEXIA_DATABASE_URL=f"postgresql+psycopg2://nexia_app:{os.environ['NEXIA_APP_CLAVE']}@127.0.0.1:5432/{db}", NEXIA_ENTORNO='prueba', NEXIA_CLAVE_CIFRADO=os.environ.get('NEXIA_CLAVE_CIFRADO', 'manuales-local'))
from fastapi.testclient import TestClient
from app.main import app
cliente = TestClient(app)
from tests.integration.utils.datos import empresa, token, cabecera, ejecutar
e = empresa(url)
import importlib
mod = importlib.import_module(esc)
mod.cargar(cliente, url, e, token, cabecera, ejecutar)
# rotular la empresa y reemplazar los RUC de las pruebas por RUC ficticios (rango 2099999…)
from scripts.demo_empresa import ruc
ejecutar(url, "UPDATE empresa SET razon_social = %s, ruc = %s WHERE id = %s RETURNING 1", (mod.RAZON, ruc(mod.N), e['id']))
filas = ejecutar(url, "SELECT id::text FROM tercero WHERE empresa_id = %s AND tipo_documento = '6' AND numero_documento NOT LIKE '2099999%%' ORDER BY nombre", (e['id'],))
for i, (tid,) in enumerate(filas):
    ejecutar(url, "UPDATE tercero SET numero_documento = %s WHERE id = %s RETURNING 1", (ruc(200 + mod.N * 20 + i), tid))
ejecutar(url, "UPDATE usuario SET nombre = 'Jefe de operaciones' WHERE correo = %s RETURNING 1", (e['admin'],))
json.dump({'correo': e['admin'], 'clave': 'Clave-prueba-123', 'db': db}, open(f'/tmp/man_{db}.json', 'w'))
print('listo', db, e['admin'])
