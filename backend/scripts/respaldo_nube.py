"""Respaldo diario fuera del servidor y simulacro de restauración (D-118).

  python scripts/respaldo_nube.py respaldar
      pg_dump (formato custom) de NEXIA_RESPALDO_URL o DATABASE_URL, con su huella SHA-256, al destino
      NEXIA_RESPALDO_DESTINO y borra los respaldos con más de NEXIA_RESPALDO_DIAS días (30 por defecto).
  python scripts/respaldo_nube.py simulacro
      Baja el último respaldo, verifica su huella, lo restaura en una base temporal, compara el número de filas de cada
      tabla con la base de origen e informa el tiempo de recuperación y la antigüedad del respaldo; borra la base temporal.

Destinos: s3://cubeta/prefijo (cualquier almacenamiento compatible con S3; credenciales AWS_ACCESS_KEY_ID,
AWS_SECRET_ACCESS_KEY y, si no es AWS, AWS_ENDPOINT_URL) o archivo:///carpeta (pruebas y servidores propios).
Pensado para un servicio programado (cron) en Railway con la imagen Dockerfile.respaldo. Cada ejecución escribe una
línea JSON en la salida y termina con código distinto de cero si falla. Las credenciales solo van en variables de entorno.
"""
import hashlib
import json
import os
import shutil
import sys
import tempfile
import time
from datetime import datetime, timedelta, timezone
from urllib.parse import urlparse

import psycopg2
from psycopg2 import sql

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import respaldo  # noqa: E402

PREFIJO = 'nexia_'


def _url() -> str:
    u = os.environ.get('NEXIA_RESPALDO_URL') or os.environ.get('DATABASE_URL')
    if not u:
        sys.exit('Defina NEXIA_RESPALDO_URL o DATABASE_URL')
    return u.replace('postgresql+psycopg2://', 'postgresql://')


def _huella(ruta: str) -> str:
    h = hashlib.sha256()
    with open(ruta, 'rb') as f:
        for bloque in iter(lambda: f.read(1 << 20), b''):
            h.update(bloque)
    return h.hexdigest()


class Destino:
    """Lista, sube, baja y borra objetos en el destino del respaldo."""

    def __init__(self, url: str):
        p = urlparse(url)
        self.tipo, self.prefijo = p.scheme, p.path.strip('/')
        if self.tipo == 's3':
            import boto3
            self.cubeta, self.s3 = p.netloc, boto3.client('s3', endpoint_url=os.environ.get('AWS_ENDPOINT_URL') or None)
        elif self.tipo == 'archivo':
            self.carpeta = '/' + self.prefijo
            os.makedirs(self.carpeta, exist_ok=True)
        else:
            sys.exit(f'destino no soportado: {url} (use s3://… o archivo:///…)')

    def _clave(self, nombre: str) -> str:
        return f'{self.prefijo}/{nombre}' if self.tipo == 's3' and self.prefijo else nombre

    def listar(self) -> list[str]:
        if self.tipo == 'archivo':
            return sorted(n for n in os.listdir(self.carpeta) if n.startswith(PREFIJO))
        nombres, token = [], None
        while True:
            r = self.s3.list_objects_v2(Bucket=self.cubeta, Prefix=self._clave(PREFIJO), **({'ContinuationToken': token} if token else {}))
            nombres += [o['Key'].rsplit('/', 1)[-1] for o in r.get('Contents', [])]
            if not r.get('IsTruncated'):
                return sorted(nombres)
            token = r['NextContinuationToken']

    def subir(self, ruta: str, nombre: str) -> None:
        if self.tipo == 'archivo':
            shutil.copyfile(ruta, os.path.join(self.carpeta, nombre))
        else:
            self.s3.upload_file(ruta, self.cubeta, self._clave(nombre))

    def bajar(self, nombre: str, ruta: str) -> None:
        if self.tipo == 'archivo':
            shutil.copyfile(os.path.join(self.carpeta, nombre), ruta)
        else:
            self.s3.download_file(self.cubeta, self._clave(nombre), ruta)

    def borrar(self, nombre: str) -> None:
        if self.tipo == 'archivo':
            os.remove(os.path.join(self.carpeta, nombre))
        else:
            self.s3.delete_object(Bucket=self.cubeta, Key=self._clave(nombre))


def _fecha(nombre: str) -> datetime | None:
    try:
        return datetime.strptime(nombre[len(PREFIJO):len(PREFIJO) + 16], '%Y%m%dT%H%M%SZ').replace(tzinfo=timezone.utc)
    except ValueError:
        return None


def respaldar(destino: Destino, url: str, dias: int, ahora: datetime | None = None) -> dict:
    ahora = ahora or datetime.now(timezone.utc)
    nombre = f"{PREFIJO}{ahora.strftime('%Y%m%dT%H%M%SZ')}.dump"
    inicio = time.monotonic()
    with tempfile.TemporaryDirectory() as tmp:
        ruta = os.path.join(tmp, nombre)
        respaldo.respaldar(ruta, url)
        huella, tamano = _huella(ruta), os.path.getsize(ruta)
        with open(ruta + '.sha256', 'w') as f:
            f.write(f'{huella}  {nombre}\n')
        destino.subir(ruta, nombre)
        destino.subir(ruta + '.sha256', nombre + '.sha256')
    limite = ahora - timedelta(days=dias)
    borrados = [n for n in destino.listar() if (_fecha(n) or ahora) < limite]
    for n in borrados:
        destino.borrar(n)
    return {'accion': 'respaldo', 'archivo': nombre, 'bytes': tamano, 'sha256': huella, 'segundos': round(time.monotonic() - inicio, 1),
            'borrados_por_antiguedad': len([n for n in borrados if n.endswith('.dump')])}


def _filas(url: str) -> dict[str, int]:
    c = psycopg2.connect(url); k = c.cursor()
    k.execute("""SELECT c.relname, (xpath('/row/n/text()', query_to_xml(format('SELECT count(*) AS n FROM %I', c.relname), false, true, '')))[1]::text::bigint
                 FROM pg_class c JOIN pg_namespace s ON s.oid = c.relnamespace WHERE s.nspname = 'public' AND c.relkind = 'r' ORDER BY 1""")
    r = dict(k.fetchall()); c.close()
    return r


def simulacro(destino: Destino, url: str, ahora: datetime | None = None) -> dict:
    ahora = ahora or datetime.now(timezone.utc)
    dumps = [n for n in destino.listar() if n.endswith('.dump')]
    if not dumps:
        raise RuntimeError('no hay respaldos en el destino')
    nombre = dumps[-1]
    base = f"nexia_simulacro_{ahora.strftime('%Y%m%d%H%M%S')}"
    inicio = time.monotonic()
    with tempfile.TemporaryDirectory() as tmp:
        ruta = os.path.join(tmp, nombre)
        destino.bajar(nombre, ruta)
        destino.bajar(nombre + '.sha256', ruta + '.sha256')
        esperada = open(ruta + '.sha256').read().split()[0]
        if _huella(ruta) != esperada:
            raise RuntimeError(f'la huella de {nombre} no coincide: el respaldo está dañado')
        url_tmp = respaldo.restaurar(ruta, base, url)
    try:
        segundos = round(time.monotonic() - inicio, 1)
        origen, restaurada = _filas(url), _filas(url_tmp)
        faltan = sorted(set(origen) - set(restaurada))
        menos = {t: (restaurada[t], origen[t]) for t in sorted(restaurada) if t in origen and restaurada[t] > origen[t]}
    finally:
        c = psycopg2.connect(url); c.autocommit = True
        c.cursor().execute(sql.SQL('DROP DATABASE IF EXISTS {} WITH (FORCE)').format(sql.Identifier(base)))
        c.close()
    antiguedad = ahora - _fecha(nombre)
    return {'accion': 'simulacro', 'archivo': nombre, 'tablas': len(restaurada), 'tablas_faltantes': faltan, 'tablas_con_mas_filas_que_el_origen': menos,
            'segundos_recuperacion': segundos, 'horas_antiguedad': round(antiguedad.total_seconds() / 3600, 1), 'correcto': not faltan and not menos}


def main() -> int:
    if len(sys.argv) < 2 or sys.argv[1] not in ('respaldar', 'simulacro'):
        print(__doc__); return 2
    destino = Destino(os.environ.get('NEXIA_RESPALDO_DESTINO') or sys.exit('Defina NEXIA_RESPALDO_DESTINO'))
    try:
        r = respaldar(destino, _url(), int(os.environ.get('NEXIA_RESPALDO_DIAS', '30'))) if sys.argv[1] == 'respaldar' else simulacro(destino, _url())
    except Exception as ex:  # el cron necesita una línea clara y un código de salida de error
        print(json.dumps({'accion': sys.argv[1], 'error': str(ex)}, ensure_ascii=False)); return 1
    print(json.dumps(r, ensure_ascii=False))
    return 0 if r.get('correcto', True) else 1


if __name__ == '__main__':
    sys.exit(main())
