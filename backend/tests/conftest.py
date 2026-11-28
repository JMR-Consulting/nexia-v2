"""Base de pruebas: se crea desde cero con Alembic en cada corrida y la app se conecta como nexia_app.

Requiere NEXIA_PRUEBAS_ADMIN_URL (superusuario o dueño, p. ej. postgresql://postgres:<clave>@127.0.0.1/postgres).
La clave de nexia_app se genera al azar en cada corrida: no hay credenciales en el repositorio.
No se exportan DATABASE_URL, ENVIRONMENT ni CORS_ORIGINS en el shell (CLAUDE.md): la configuración se fija aquí.
"""
import os
import secrets
import subprocess
import sys

import psycopg2
import pytest
from psycopg2 import sql

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BD = 'nexia_pruebas_fase2'
ADMIN = os.environ.get('NEXIA_PRUEBAS_ADMIN_URL')
if not ADMIN:
    pytest.exit('Defina NEXIA_PRUEBAS_ADMIN_URL para correr las pruebas', returncode=2)
CLAVE_APP = secrets.token_hex(16)
URL_BD = ADMIN.rsplit('/', 1)[0] + '/' + BD


def _crear_base():
    c = psycopg2.connect(ADMIN); c.autocommit = True; k = c.cursor()
    k.execute(sql.SQL('DROP DATABASE IF EXISTS {} WITH (FORCE)').format(sql.Identifier(BD)))
    k.execute(sql.SQL('CREATE DATABASE {}').format(sql.Identifier(BD)))
    c.close()
    env = dict(os.environ, NEXIA_MIGRACION_URL=URL_BD)
    r = subprocess.run([sys.executable, '-m', 'alembic', 'upgrade', 'head'], cwd=RAIZ, env=env, capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError(r.stderr)
    c = psycopg2.connect(URL_BD); c.autocommit = True
    c.cursor().execute(sql.SQL('ALTER ROLE nexia_app LOGIN PASSWORD {}').format(sql.Literal(CLAVE_APP)))
    c.close()


_crear_base()
usuario_host = URL_BD.split('@', 1)[1]
os.environ['NEXIA_DATABASE_URL'] = f'postgresql+psycopg2://nexia_app:{CLAVE_APP}@{usuario_host}'
os.environ['NEXIA_INTENTOS_LOGIN_POR_MINUTO'] = '5'
os.environ['NEXIA_CLAVE_CIFRADO'] = secrets.token_hex(24)   # llave de prueba al azar (credenciales SIRE)
sys.path.insert(0, RAIZ)


@pytest.fixture(scope='session')
def url_admin_bd():
    return URL_BD


@pytest.fixture
def cliente():
    from fastapi.testclient import TestClient

    from app.main import app
    c = psycopg2.connect(URL_BD); c.autocommit = True
    c.cursor().execute('DELETE FROM intento_ingreso')   # cada prueba empieza sin intentos de ingreso previos
    c.close()
    return TestClient(app)
