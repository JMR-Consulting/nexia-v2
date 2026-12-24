"""Validación de los libros electrónicos 5.1, 5.3 y 6.1 antes de llevarlos al PLE de SUNAT (D-244). Aplica las reglas del Anexo 2 de la
R.S. 286-2009/SUNAT (hojas «Reglas Generales», «Reglas Comprobantes de Pago», «5 Libro Diario» y «6 Libro Mayor» de la estructura que entregó
Pablo): nombre del archivo, número de campos, longitudes, formatos, documento de identidad con módulo 11 del RUC, serie y número por tipo de
comprobante, fechas dentro del periodo, cargo y abono excluyentes, cuadre del periodo, dato estructurado del campo 20, cuentas del 5.3 y
unicidad de la llave. Funciones puras: reciben el texto del archivo como lo descarga NEX.IA."""
import re
from datetime import date
from decimal import Decimal

PROHIBIDOS = re.compile(r'[|/\\]')
ALFANUMERICO = re.compile(r'^[A-Za-z0-9(),.\- ]*$')
IMPORTE = re.compile(r'^\d{1,12}\.\d{2}$')
FECHA = re.compile(r'^(\d{2})/(\d{2})/(\d{4})$')
NOMBRE = re.compile(r'^LE(\d{11})(\d{4})(\d{2})00(050100|050300|060100)00([012])([01])([12])1\.TXT$')
DOCUMENTO = {'0': (15, 'A', False), '1': (8, 'N', True), '4': (12, 'A', False), '6': (11, 'N', True), '7': (12, 'A', False), 'A': (15, 'N', True)}
SERIE_ELECTRONICA = {'01': r'E001|F[A-Z0-9]{3}', '03': r'EB01|B[A-Z0-9]{3}', '07': r'E001|EB01|F[A-Z0-9]{3}|B[A-Z0-9]{3}',
                     '08': r'E001|EB01|F[A-Z0-9]{3}|B[A-Z0-9]{3}', '02': r'E001', '04': r'E001'}
TABLA_17 = {'01', '02', '03', '04', '05', '06', '07', '99'}
REGISTROS = {'140100', '080100', '080200'}


def ruc_valido(ruc: str) -> bool:
    """Dígito verificador del RUC por módulo 11."""
    if not re.fullmatch(r'(10|15|16|17|20)\d{9}', ruc):
        return False
    suma = sum(int(d) * p for d, p in zip(ruc[:10], (5, 4, 3, 2, 7, 6, 5, 4, 3, 2)))
    return int(ruc[10]) == (11 - suma % 11) % 10


def _fecha(v: str) -> date | None:
    m = FECHA.match(v)
    if not m:
        return None
    try:
        return date(int(m[3]), int(m[2]), int(m[1]))
    except ValueError:
        return None


def _fin(periodo: str) -> date:
    a, m = int(periodo[:4]), int(periodo[5:7])
    return date(a + (m == 12), m % 12 + 1, 1)


def _texto(obs: list, n: int, campo: int, v: str, largo: int, obligatorio: bool) -> None:
    if obligatorio and not v:
        obs.append((n, campo, 'es obligatorio'))
    elif len(v) > largo:
        obs.append((n, campo, f'excede {largo} caracteres'))
    elif PROHIBIDOS.search(v):
        obs.append((n, campo, 'contiene «|», «/» o «\\»'))


def _alfa(obs: list, n: int, campo: int, v: str, largo: int) -> None:
    if len(v) > largo:
        obs.append((n, campo, f'excede {largo} caracteres'))
    elif not ALFANUMERICO.match(v):
        obs.append((n, campo, 'solo admite letras, números y ( ) , . -'))


def _documento(obs: list, n: int, tipo: str, numero: str) -> None:
    if not tipo:
        if numero:
            obs.append((n, 8, 'falta el tipo de documento de identidad del número informado'))
        return
    if tipo not in DOCUMENTO:
        obs.append((n, 8, f'tipo de documento de identidad «{tipo}» no está en la tabla 2'))
        return
    largo, clase, fijo = DOCUMENTO[tipo]
    if not numero:
        obs.append((n, 9, 'falta el número de documento de identidad'))
    elif (fijo and len(numero) != largo) or len(numero) > largo:
        obs.append((n, 9, f'el documento tipo {tipo} debe tener {"exactamente " if fijo else "hasta "}{largo} caracteres'))
    elif clase == 'N' and not numero.isdigit() or clase == 'A' and not numero.isalnum():
        obs.append((n, 9, 'el documento solo admite ' + ('números' if clase == 'N' else 'letras y números')))
    elif tipo == '6' and not ruc_valido(numero):
        obs.append((n, 9, f'el RUC {numero} no pasa el dígito verificador'))


def _comprobante(obs: list, n: int, tipo: str, serie: str, numero: str) -> None:
    if not re.fullmatch(r'\d{2}', tipo):
        obs.append((n, 10, 'el tipo de comprobante debe tener 2 dígitos (tabla 10)'))
        return
    _alfa(obs, n, 11, serie, 20)
    if not numero:
        obs.append((n, 12, 'es obligatorio'))
        return
    _alfa(obs, n, 12, numero, 20)
    if tipo in SERIE_ELECTRONICA:
        if not (re.fullmatch(r'\d{4}', serie) or re.fullmatch(SERIE_ELECTRONICA[tipo], serie)):
            obs.append((n, 11, f'la serie «{serie}» no corresponde al tipo {tipo}: 4 dígitos si es físico o {SERIE_ELECTRONICA[tipo].replace("|", ", ")} si es electrónico'))
        if not (numero.isdigit() and int(numero) > 0 and len(numero) <= 8):
            obs.append((n, 12, f'el número del comprobante tipo {tipo} debe ser numérico, mayor a cero y de hasta 8 dígitos'))


def _registros(contenido: str) -> list[list[str]]:
    filas = []
    for linea in contenido.replace('\r\n', '\n').split('\n'):
        if linea:
            filas.append(linea[:-1].split('|') if linea.endswith('|') else [None, *linea.split('|')])
    return filas


def validar_nombre(archivo: str, ruc: str, periodo: str, libro: str, con_datos: bool) -> list[str]:
    m = NOMBRE.match(archivo)
    if not m:
        return [f'el nombre «{archivo}» no sigue la estructura LE + RUC + AAAA + MM + 00 + libro + 00 + O + I + M + 1 .TXT']
    obs = []
    if m[1] != ruc:
        obs.append('el RUC del nombre no es el de la empresa')
    if f'{m[2]}-{m[3]}' != periodo or m[4] != libro:
        obs.append('el periodo o el libro del nombre no coinciden con el contenido')
    if (m[6] == '1') != con_datos:
        obs.append('el indicador de contenido del nombre no coincide con el archivo')
    return obs


def validar_diario(contenido: str, periodo: str, cuentas: set[str]) -> list[tuple[int, int, str]]:
    """Estructuras 5.1 y 6.1 (campos 1 a 21). Devuelve (registro, campo, observación); campo 0 es el archivo entero."""
    obs: list[tuple[int, int, str]] = []
    informado, fin = periodo.replace('-', '') + '00', _fin(periodo)
    cargos = abonos = Decimal('0')
    llaves: set[tuple] = set()
    for n, f in enumerate(_registros(contenido), 1):
        if f[0] is None:
            obs.append((n, 0, 'el registro no termina en «|»'))
            continue
        if len(f) != 21:
            obs.append((n, 0, f'tiene {len(f)} campos y la estructura pide 21'))
            continue
        if not re.fullmatch(r'\d{4}(0[1-9]|1[0-2])00', f[0]):
            obs.append((n, 1, 'el periodo debe tener el formato AAAAMM00'))
        elif f[0] > informado:
            obs.append((n, 1, 'el periodo es posterior al informado'))
        elif (f[0] == informado) != (f[20] == '1'):
            obs.append((n, 21, 'el estado 1 corresponde solo a operaciones del periodo informado'))
        _texto(obs, n, 2, f[1], 40, True)
        if not re.fullmatch(r'[AMC][A-Za-z0-9]{1,9}', f[2]):
            obs.append((n, 3, 'el correlativo debe tener de 2 a 10 caracteres y empezar con A, M o C'))
        if not re.fullmatch(r'\d{1,24}', f[3]):
            obs.append((n, 4, 'la cuenta debe ser numérica de hasta 24 dígitos'))
        elif cuentas and f[3] not in cuentas:
            obs.append((n, 4, f'la cuenta {f[3]} no está en el detalle del plan contable (5.3)'))
        _texto(obs, n, 5, f[4], 24, False)
        _alfa(obs, n, 6, f[5], 24)
        if not re.fullmatch(r'[A-Z]{3}', f[6]):
            obs.append((n, 7, 'la moneda debe ser el código de 3 letras de la tabla 4'))
        _documento(obs, n, f[7], f[8])
        _comprobante(obs, n, f[9], f[10], f[11])
        for campo, obligatorio in ((13, False), (14, False), (15, True)):
            v = f[campo - 1]
            if not v:
                if obligatorio:
                    obs.append((n, campo, 'es obligatorio'))
                continue
            d = _fecha(v)
            if d is None:
                obs.append((n, campo, 'la fecha debe tener el formato DD/MM/AAAA'))
            elif campo != 14 and d >= fin:
                obs.append((n, campo, 'la fecha es posterior al periodo informado'))
        _texto(obs, n, 16, f[15], 200, True)
        _texto(obs, n, 17, f[16], 200, False)
        ok = True
        for campo in (18, 19):
            if not IMPORTE.match(f[campo - 1]):
                obs.append((n, campo, 'el importe debe ser positivo, con punto decimal, 2 decimales y sin comas de miles'))
                ok = False
        if ok:
            cargo, abono = Decimal(f[17]), Decimal(f[18])
            if cargo and abono:
                obs.append((n, 18, 'el cargo y el abono son excluyentes'))
            if f[20] == '1':
                cargos, abonos = cargos + cargo, abonos + abono
        if f[19]:
            partes = f[19].split('&')
            if len(f[19]) > 92:
                obs.append((n, 20, 'el dato estructurado excede 92 caracteres'))
            elif len(partes) != 4 or partes[0] not in REGISTROS or not re.fullmatch(r'\d{4}(0[1-9]|1[0-2])00', partes[1]) \
                    or not 0 < len(partes[2]) <= 40 or not re.fullmatch(r'[AMC][A-Za-z0-9]{1,9}', partes[3]):
                obs.append((n, 20, 'el dato estructurado debe ser registro (140100, 080100 o 080200) & periodo AAAAMM00 & CUO & correlativo'))
        if f[20] not in ('1', '8', '9'):
            obs.append((n, 21, 'el estado debe ser 1, 8 o 9'))
        llave = (f[0], f[1], f[2], f[3], f[11])
        if llave in llaves:
            obs.append((n, 0, 'repite la llave única (periodo, CUO, correlativo, cuenta y número de documento)'))
        llaves.add(llave)
    if cargos != abonos:
        obs.append((0, 18, f'el total del cargo ({cargos}) no es igual al total del abono ({abonos})'))
    return obs


def validar_plan(contenido: str, periodo: str) -> list[tuple[int, int, str]]:
    """Estructura 5.3 (campos 1 a 8)."""
    obs: list[tuple[int, int, str]] = []
    informado, vistas = periodo.replace('-', '') + '00', set()
    for n, f in enumerate(_registros(contenido), 1):
        if f[0] is None:
            obs.append((n, 0, 'el registro no termina en «|»'))
            continue
        if len(f) != 8:
            obs.append((n, 0, f'tiene {len(f)} campos y la estructura pide 8'))
            continue
        if not re.fullmatch(r'\d{4}(0[1-9]|1[0-2])\d{2}', f[0]) or f[0] > informado:
            obs.append((n, 1, 'el periodo debe tener el formato AAAAMM00 y no ser posterior al informado'))
        elif (f[0] == informado) != (f[7] == '1'):
            obs.append((n, 8, 'el estado 1 corresponde solo a cuentas del periodo informado'))
        if not re.fullmatch(r'\d{3,24}', f[1]):
            obs.append((n, 2, 'la cuenta debe ser numérica de 3 a 24 dígitos'))
        elif f[1] in vistas:
            obs.append((n, 2, f'la cuenta {f[1]} está repetida'))
        vistas.add(f[1])
        _texto(obs, n, 3, f[2], 100, True)
        if f[3] not in TABLA_17:
            obs.append((n, 4, 'el plan de cuentas debe ser un código de la tabla 17'))
        _texto(obs, n, 5, f[4], 60, f[3] == '99')
        if f[5] or f[6]:
            obs.append((n, 6, 'la cuenta corporativa no se usa en NEX.IA'))
        if f[7] not in ('1', '8', '9'):
            obs.append((n, 8, 'el estado debe ser 1, 8 o 9'))
    return obs
