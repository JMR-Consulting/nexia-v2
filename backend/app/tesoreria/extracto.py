"""Conciliación bancaria (D-196), funciones puras: lectura del extracto bancario (CSV o Excel) y cruce con los cobros y pagos de
Tesorería.

Formato del extracto: una fila de títulos y una fila por operación. Se reconocen los títulos por su nombre, sin importar mayúsculas
ni tildes: fecha; descripción (o concepto, detalle, glosa); operación (o número de operación, número, referencia, documento); y el
importe en una columna con signo (importe, monto) o en dos (cargo, débito, retiro, egreso / abono, crédito, depósito, ingreso).
Así se leen los extractos que bajan de la banca por internet de los bancos peruanos sin una plantilla por banco: con la muestra
real de cada banco se agregan sus títulos si hiciera falta.

Cruce automático, en este orden y siempre por el mismo importe con signo (abono = cobro, cargo = pago):
1. mismo número de operación, si ambos lo tienen;
2. un único movimiento con ese importe dentro de ±3 días y una única línea del extracto que lo pretende.
Lo demás queda para conciliar a mano.
"""
import csv
import io
import re
import unicodedata
from datetime import date, datetime
from decimal import Decimal, InvalidOperation

from openpyxl import load_workbook

FECHA = ('fecha', 'fecha operacion', 'fecha de operacion', 'fecha valor', 'f operacion')
DESCRIPCION = ('descripcion', 'concepto', 'detalle', 'glosa', 'descripcion operacion')
OPERACION = ('operacion', 'numero de operacion', 'nro operacion', 'n operacion', 'numero', 'referencia', 'documento', 'nro de operacion', 'n de operacion')
IMPORTE = ('importe', 'monto')
CARGO = ('cargo', 'cargos', 'debito', 'debe', 'retiro', 'retiros', 'egreso', 'egresos')
ABONO = ('abono', 'abonos', 'credito', 'haber', 'deposito', 'depositos', 'ingreso', 'ingresos')
DIAS = 3
MAX_LINEAS = 5000


class ExtractoInvalido(ValueError):
    pass


def _clave(texto) -> str:
    t = re.sub(r'[º°#:.]', ' ', str(texto or ''))
    t = unicodedata.normalize('NFKD', t).encode('ascii', 'ignore').decode().lower()
    return re.sub(r'\s+', ' ', t).strip()


def importe(valor) -> Decimal | None:
    """Admite 1,234.56 · 1.234,56 · -150 · (150.00) · S/ 1 200,00. Vacío es None."""
    if valor is None:
        return None
    if isinstance(valor, (int, float, Decimal)):
        return Decimal(str(valor)).quantize(Decimal('0.01'))
    t = str(valor).strip().replace('S/', '').replace('US$', '').replace('$', '').replace(' ', '').replace(' ', '')
    if not t or t == '-':
        return None
    negativo = t.startswith('(') and t.endswith(')')
    t = t.strip('()')
    if ',' in t and '.' in t:
        t = t.replace('.', '').replace(',', '.') if t.rfind(',') > t.rfind('.') else t.replace(',', '')
    elif ',' in t:
        t = t.replace(',', '.') if re.search(r',\d{1,2}$', t) else t.replace(',', '')
    try:
        d = Decimal(t).quantize(Decimal('0.01'))
    except InvalidOperation as ex:
        raise ExtractoInvalido(f'importe ilegible: {str(valor)[:30]}') from ex
    return -d if negativo else d


def fecha(valor) -> date:
    if isinstance(valor, datetime):
        return valor.date()
    if isinstance(valor, date):
        return valor
    t = str(valor or '').strip()
    for f in ('%d/%m/%Y', '%Y-%m-%d', '%d-%m-%Y', '%d/%m/%y', '%d.%m.%Y'):
        try:
            return datetime.strptime(t, f).date()
        except ValueError:
            pass
    raise ExtractoInvalido(f'fecha ilegible: {t[:20]}')


def _filas(contenido: bytes) -> list[list]:
    if contenido[:2] == b'PK':
        try:
            hoja = load_workbook(io.BytesIO(contenido), read_only=True, data_only=True).worksheets[0]
        except Exception as ex:   # noqa: BLE001 (archivo Excel dañado o de otro tipo)
            raise ExtractoInvalido('el archivo Excel no se puede leer') from ex
        return [list(f) for f in hoja.iter_rows(values_only=True)]
    try:
        texto = contenido.decode('utf-8-sig')
    except UnicodeDecodeError:
        texto = contenido.decode('latin-1')
    muestra = texto[:2000]
    separador = max((';', ',', '\t', '|'), key=muestra.count)
    return list(csv.reader(io.StringIO(texto), delimiter=separador))


def _columna(titulos: list[str], nombres: tuple) -> int | None:
    for i, t in enumerate(titulos):
        if t in nombres:
            return i
    return None


def leer(contenido: bytes) -> list[dict]:
    """Líneas del extracto: fecha, descripción, operación e importe con signo (abono positivo, cargo negativo)."""
    filas = [f for f in _filas(contenido) if any(str(x or '').strip() for x in f)]
    for n, f in enumerate(filas[:15]):                         # los bancos ponen unas líneas de cabecera antes de los títulos
        titulos = [_clave(x) for x in f]
        cf = _columna(titulos, FECHA)
        if cf is not None:
            break
    else:
        raise ExtractoInvalido('no se encontró la fila de títulos con la columna «Fecha»')
    cd, co, ci = _columna(titulos, DESCRIPCION), _columna(titulos, OPERACION), _columna(titulos, IMPORTE)
    cc, ca = _columna(titulos, CARGO), _columna(titulos, ABONO)
    if ci is None and (cc is None or ca is None):
        raise ExtractoInvalido('el extracto debe traer «Importe» con signo, o «Cargo» y «Abono»')
    lineas = []
    for f in filas[n + 1:]:
        celda = lambda i: f[i] if i is not None and i < len(f) else None
        if celda(cf) in (None, '') and not any(str(x or '').strip() for x in f[1:]):
            continue
        if ci is not None:
            monto = importe(celda(ci))
        else:
            cargo, abono = importe(celda(cc)), importe(celda(ca))
            if cargo and abono:
                raise ExtractoInvalido(f'una fila trae cargo y abono a la vez: {celda(cf)}')
            monto = abono if abono else (-abs(cargo) if cargo else None)
        if not monto:
            continue                                            # filas de saldo o de subtotal sin movimiento
        op = str(celda(co) or '').strip()
        lineas.append({'fecha': fecha(celda(cf)), 'descripcion': str(celda(cd) or '').strip()[:200] or 'Sin descripción',
                       'operacion': op[:40] if op else None, 'importe': monto})
        if len(lineas) > MAX_LINEAS:
            raise ExtractoInvalido(f'el extracto pasa de {MAX_LINEAS} operaciones: cárguelo por partes')
    if not lineas:
        raise ExtractoInvalido('el extracto no trae operaciones')
    return lineas


def cruzar(lineas: list[dict], movimientos: list[dict]) -> dict[int, str]:
    """lineas: [{linea, fecha, operacion, importe}] sin conciliar; movimientos: [{id, fecha, operacion, importe con signo}] sin conciliar.
    Devuelve {linea: id del movimiento}."""
    libres = {m['id']: m for m in movimientos}
    asignado: dict[int, str] = {}
    norm = lambda x: re.sub(r'\D', '', x or '').lstrip('0')
    for x in lineas:
        if not x['operacion'] or not norm(x['operacion']):
            continue
        m = next((m for m in libres.values() if m['importe'] == x['importe'] and norm(m['operacion']) == norm(x['operacion'])), None)
        if m:
            asignado[x['linea']] = m['id']
            del libres[m['id']]
    pendientes = [x for x in lineas if x['linea'] not in asignado]
    cerca = lambda a, b: abs((a['fecha'] - b['fecha']).days) <= DIAS and a['importe'] == b['importe']
    for x in pendientes:
        candidatos = [m for m in libres.values() if cerca(x, m)]
        if len(candidatos) == 1 and sum(1 for y in pendientes if y['linea'] not in asignado and cerca(y, candidatos[0])) == 1:
            asignado[x['linea']] = candidatos[0]['id']
            del libres[candidatos[0]['id']]
    return asignado


def rango(lineas: list[dict]) -> tuple[date, date]:
    return min(x['fecha'] for x in lineas), max(x['fecha'] for x in lineas)

