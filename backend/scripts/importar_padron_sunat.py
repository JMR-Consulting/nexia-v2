"""Carga el padrón reducido del RUC de SUNAT en la tabla padron_sunat (D-095).

SUNAT publica cada día el archivo padron_reducido_ruc.zip (texto separado por «|», ISO-8859-1, con fila de títulos):
RUC, nombre o razón social, estado del contribuyente, condición de domicilio, ubigeo y las partes del domicilio fiscal.
El guion lo descarga (o toma un .zip/.txt ya descargado), lo lee por partes, lo pasa con COPY a una tabla temporal y
reemplaza el padrón en una sola transacción: si algo falla, queda el padrón anterior.

Uso:
  NEXIA_MIGRACION_URL=postgresql://dueño@host/base python scripts/importar_padron_sunat.py            (descarga de SUNAT)
  NEXIA_MIGRACION_URL=... python scripts/importar_padron_sunat.py C:\\ruta\\padron_reducido_ruc.zip   (archivo local)
"""
import io
import os
import sys
import tempfile
import time
import unicodedata
import urllib.request
import zipfile

import psycopg2

URL_SUNAT = 'http://www2.sunat.gob.pe/padron_reducido_ruc.zip'
TITULOS = {'ruc': 'RUC', 'razon': 'NOMBRE O RAZÓN SOCIAL', 'estado': 'ESTADO DEL CONTRIBUYENTE',
           'condicion': 'CONDICIÓN DE DOMICILIO', 'ubigeo': 'UBIGEO'}
DOMICILIO = ('TIPO DE VÍA', 'NOMBRE DE VÍA', 'CÓDIGO DE ZONA', 'TIPO DE ZONA', 'NÚMERO', 'INTERIOR', 'LOTE', 'DEPARTAMENTO',
             'MANZANA', 'KILÓMETRO')
ROTULO = {'NÚMERO': 'NRO.', 'INTERIOR': 'INT.', 'LOTE': 'LOTE', 'DEPARTAMENTO': 'DPTO.', 'MANZANA': 'MZA.', 'KILÓMETRO': 'KM.'}


def _normal(t: str) -> str:
    """Títulos sin tildes ni espacios sobrantes: SUNAT los ha publicado con y sin tildes."""
    return ''.join(x for x in unicodedata.normalize('NFD', t.strip().upper()) if unicodedata.category(x) != 'Mn')


def _vacio(v: str) -> bool:
    return v in ('', '-', '----')


def _limpio(v: str) -> str:
    return v.replace('\\', '/').replace('\t', ' ').replace('\r', ' ').replace('\n', ' ').strip()


def descargar(destino: str, avance=print) -> str:
    avance(f'Descargando el padrón de SUNAT ({URL_SUNAT})...')
    with urllib.request.urlopen(URL_SUNAT, timeout=120) as r, open(destino, 'wb') as f:
        total, leido, aviso = int(r.headers.get('Content-Length') or 0), 0, time.time()
        while bloque := r.read(1 << 20):
            f.write(bloque); leido += len(bloque)
            if time.time() - aviso > 5:
                avance(f'  {leido >> 20} MB' + (f' de {total >> 20} MB' if total else '')); aviso = time.time()
    return destino


def abrir_texto(ruta: str):
    if ruta.lower().endswith('.zip'):
        z = zipfile.ZipFile(ruta)
        nombre = next(n for n in z.namelist() if n.lower().endswith('.txt'))
        return io.TextIOWrapper(z.open(nombre), encoding='latin-1', newline='')
    return open(ruta, encoding='latin-1', newline='')


def filas_copy(texto, cuenta: list):
    """Convierte el padrón a líneas para COPY (texto, separador tabulador). Descarta filas sin RUC de 11 dígitos."""
    titulos = [_normal(t) for t in texto.readline().rstrip('\r\n').split('|')]
    faltan = [t for t in list(TITULOS.values()) + list(DOMICILIO) if _normal(t) not in titulos]
    if faltan:
        raise SystemExit(f'El archivo no tiene el formato esperado del padrón de SUNAT; faltan columnas: {", ".join(faltan)}')
    pos = {k: titulos.index(_normal(v)) for k, v in TITULOS.items()}
    dom = [(titulos.index(_normal(t)), ROTULO.get(t)) for t in DOMICILIO]
    for linea in texto:
        c = linea.rstrip('\r\n').split('|')
        if len(c) < len(titulos) - 1:
            continue
        ruc = c[pos['ruc']].strip()
        razon, estado, condicion = (_limpio(c[pos[k]])[:250 if k == 'razon' else 40] for k in ('razon', 'estado', 'condicion'))
        if len(ruc) != 11 or not ruc.isdigit() or not razon or not estado or not condicion:
            continue
        ubigeo = c[pos['ubigeo']].strip()
        ubigeo = ubigeo if len(ubigeo) == 6 and ubigeo.isdigit() else '\\N'
        partes = [(f'{r} ' if r else '') + _limpio(c[i]) for i, r in dom if not _vacio(_limpio(c[i]))]
        direccion = ' '.join(partes) or '\\N'
        cuenta[0] += 1
        yield f'{ruc}\t{razon}\t{estado}\t{condicion}\t{ubigeo}\t{direccion}\n'


class _Flujo(io.RawIOBase):
    """Adapta el generador de líneas a un archivo que COPY puede leer por partes."""

    def __init__(self, lineas):
        self.lineas, self.resto = lineas, b''

    def readable(self):
        return True

    def readinto(self, b):
        partes, largo = [self.resto], len(self.resto)
        while largo < len(b):
            try:
                linea = next(self.lineas).encode('utf-8')
            except StopIteration:
                break
            partes.append(linea); largo += len(linea)
        datos = b''.join(partes)
        n = min(len(b), len(datos))
        b[:n], self.resto = datos[:n], datos[n:]
        return n


def importar(conn, ruta: str, origen: str, avance=print) -> int:
    cuenta = [0]
    k = conn.cursor()
    k.execute('CREATE TEMP TABLE padron_nuevo (ruc text, razon_social text, estado text, condicion text, ubigeo text, direccion text) ON COMMIT DROP')
    avance('Leyendo el padrón...')
    with abrir_texto(ruta) as texto:
        k.copy_expert('COPY padron_nuevo FROM STDIN', io.BufferedReader(_Flujo(filas_copy(texto, cuenta)), 1 << 20))
    if cuenta[0] == 0:
        raise SystemExit('El archivo no trae registros válidos; se conserva el padrón anterior.')
    avance(f'  {cuenta[0]:,} registros leídos. Reemplazando el padrón...')
    k.execute('TRUNCATE padron_sunat')
    k.execute("""INSERT INTO padron_sunat (ruc, razon_social, estado, condicion, ubigeo, direccion)
                 SELECT DISTINCT ON (ruc) ruc, razon_social, estado, condicion, ubigeo, direccion FROM padron_nuevo ORDER BY ruc""")
    registros = k.rowcount
    k.execute('INSERT INTO padron_sunat_carga (registros, origen) VALUES (%s, %s)', (registros, origen[:300]))
    k.execute('ANALYZE padron_sunat')
    return registros


def padron_vigente(conn) -> tuple:
    """(fecha de la última carga en Lima, registros) o (None, 0)."""
    k = conn.cursor()
    k.execute("SELECT (cargado_en AT TIME ZONE 'America/Lima')::date, registros FROM padron_sunat_carga ORDER BY cargado_en DESC LIMIT 1")
    return k.fetchone() or (None, 0)


def actualizar(conn, archivo: str | None = None, avance=print) -> int:
    """Descarga (si no se da archivo) e importa; confirma la transacción. Devuelve los registros cargados."""
    if archivo:
        registros = importar(conn, archivo, os.path.basename(archivo), avance)
    else:
        with tempfile.TemporaryDirectory() as d:
            ruta = descargar(os.path.join(d, 'padron_reducido_ruc.zip'), avance)
            registros = importar(conn, ruta, URL_SUNAT, avance)
    conn.commit()
    avance(f'Padrón de SUNAT actualizado: {registros:,} contribuyentes.')
    return registros


if __name__ == '__main__':
    url = os.environ.get('NEXIA_MIGRACION_URL')
    if not url:
        sys.exit('Defina NEXIA_MIGRACION_URL con el usuario dueño de la base.')
    c = psycopg2.connect(url)
    try:
        actualizar(c, sys.argv[1] if len(sys.argv) > 1 else None)
    finally:
        c.close()
