"""Respaldo y restauración de una base NEX.IA v2 (Linux, macOS y Windows).

  python scripts/respaldo.py respaldar <archivo.dump>
      Usa NEXIA_RESPALDO_URL (conexión del dueño del esquema). Formato custom de pg_dump: incluye datos, funciones,
      triggers, políticas RLS, dueños y privilegios.
  python scripts/respaldo.py restaurar <archivo.dump> <base_destino>
      Usa NEXIA_RESPALDO_URL (superusuario o dueño; se conecta a su base para crear la de destino). La base de destino
      no debe existir. Los roles (nexia_app, nexia_motor, nexia_seguridad, nexia_mod_*) son del servidor: deben existir
      antes, como en cualquier instalación (los crea la migración 0001).

Las credenciales nunca van en el repositorio ni en la línea de comandos: solo en la variable de entorno del comando.
"""
import os
import re
import shutil
import subprocess
import sys
from urllib.parse import urlparse, urlunparse

import psycopg2
from psycopg2 import sql


def _url():
    u = os.environ.get('NEXIA_RESPALDO_URL')
    if not u:
        sys.exit('Defina NEXIA_RESPALDO_URL para este comando')
    return u.replace('postgresql+psycopg2://', 'postgresql://')


def _entorno(url):
    p = urlparse(url)
    return dict(os.environ, PGHOST=p.hostname or 'localhost', PGPORT=str(p.port or 5432), PGUSER=p.username or '', PGPASSWORD=p.password or '')


def _binario(nombre, url):
    """pg_dump/pg_restore de la misma versión mayor que el servidor: una versión más nueva emite parámetros que el
    servidor no conoce (p. ej. transaction_timeout de la 17 frente a un servidor 16)."""
    c = psycopg2.connect(url); mayor = c.server_version // 10000; c.close()
    candidatos = [os.path.join(d, nombre) for d in (os.environ.get('NEXIA_PG_BIN'), f'/usr/lib/postgresql/{mayor}/bin') if d]
    candidatos.append(shutil.which(nombre) or nombre)
    for b in candidatos:
        if shutil.which(b):
            v = subprocess.run([b, '--version'], capture_output=True, text=True).stdout
            m = re.search(r'(\d+)\.', v)
            if m and int(m.group(1)) == mayor:
                return b
    sys.exit(f'No hay {nombre} de PostgreSQL {mayor}: instálelo o indique su carpeta en NEXIA_PG_BIN')


def respaldar(archivo, url=None):
    url = url or _url(); p = urlparse(url)
    subprocess.run([_binario('pg_dump', url), '--format=custom', '--file', archivo, p.path.lstrip('/')], env=_entorno(url), check=True)
    return archivo


def restaurar(archivo, destino, url=None):
    url = url or _url()
    c = psycopg2.connect(url); c.autocommit = True
    c.cursor().execute(sql.SQL('CREATE DATABASE {}').format(sql.Identifier(destino)))
    c.close()
    subprocess.run([_binario('pg_restore', url), '--exit-on-error', '--dbname', destino, archivo], env=_entorno(url), check=True)
    return urlunparse(urlparse(url)._replace(path='/' + destino))


if __name__ == '__main__':
    if len(sys.argv) >= 3 and sys.argv[1] == 'respaldar':
        print(respaldar(sys.argv[2]))
    elif len(sys.argv) >= 4 and sys.argv[1] == 'restaurar':
        restaurar(sys.argv[2], sys.argv[3]); print(f'restaurada en {sys.argv[3]}')
    else:
        sys.exit(__doc__)
