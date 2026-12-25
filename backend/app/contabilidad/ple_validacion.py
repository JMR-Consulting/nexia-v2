"""Validación de los libros electrónicos 5.1, 5.3, 6.1, 7.1 y 13.1 (D-244, D-247) antes de llevarlos al PLE de SUNAT (D-244). Aplica las reglas del Anexo 2 de la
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
NOMBRE = re.compile(r'^LE(\d{11})(\d{4})(\d{2})00(050100|050300|060100|130100|070100)00([012])([01])([12])1\.TXT$')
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
    if (f'{m[2]}-{m[3]}' if m[3] != '00' else m[2]) != periodo or m[4] != libro:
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


# ---- 13.1 y 7.1 (D-247): tablas 5, 6, 12, 13, 14, 18, 19 y 20 del anexo 3 (PLEAnexo3TABLASfinal.xls de SUNAT) ----
TABLA_5 = {'01', '02', '03', '04', '05', '06', '07', '08', '09', '10', '91', '92', '93', '94', '95', '96', '97', '98', '99'}
TABLA_6 = {'4A', 'BJ', 'BLL', 'BG', 'BO', 'BX', 'CT', 'CMK', 'CMQ', 'CMT', 'CEN', 'CY', 'CJ', 'DZN', 'DZP', 'BE', 'GLI', 'GRM', 'GRO', 'HLT', 'LEF', 'SET',
           'KGM', 'KTM', 'KWH', 'KT', 'CA', 'LBR', 'LTR', 'MWH', 'MTR', 'MTK', 'MTQ', 'MGM', 'MLT', 'MMT', 'MMK', 'MMQ', 'MLL', 'UM', 'ONZ', 'PF', 'PK',
           'PR', 'FOT', 'FTK', 'FTQ', 'C62', 'PG', 'ST', 'INH', 'RM', 'DR', 'STN', 'LTN', 'TNE', 'TU', 'NIU', 'ZZ', 'GLL'}
TABLA_12 = {f'{n:02d}' for n in range(1, 39)} | {f'{n}' for n in range(91, 100)}
CANTIDAD = re.compile(r'^-?\d{1,12}(\.\d{1,8})?$')
IMPORTE_SIGNO = re.compile(r'^-?\d{1,20}\.\d{2}$')


def validar_inventario(contenido: str, periodo: str) -> list[tuple[int, int, str]]:
    """Estructura 13.1 (campos 1 a 27): formatos, tablas, comprobante obligatorio en compras y ventas, productos y continuidad del saldo."""
    obs: list[tuple[int, int, str]] = []
    informado, fin = periodo.replace('-', '') + '00', _fin(periodo)
    saldos: dict[tuple, tuple] = {}
    for n, f in enumerate(_registros(contenido), 1):
        if f[0] is None:
            obs.append((n, 0, 'el registro no termina en «|»'))
            continue
        if len(f) != 27:
            obs.append((n, 0, f'tiene {len(f)} campos y la estructura pide 27'))
            continue
        if not re.fullmatch(r'\d{4}(0[1-9]|1[0-2])00', f[0]) or f[0] > informado:
            obs.append((n, 1, 'el periodo debe tener el formato AAAAMM00 y no ser posterior al informado'))
        _texto(obs, n, 2, f[1], 40, True)
        if not re.fullmatch(r'[AMC][A-Za-z0-9]{1,9}', f[2]):
            obs.append((n, 3, 'el correlativo debe tener de 2 a 10 caracteres y empezar con A, M o C'))
        if not re.fullmatch(r'\d{4,7}', f[3]):
            obs.append((n, 4, 'el establecimiento debe tener de 4 a 7 dígitos'))
        if f[4] not in ('1', '3', '9'):
            obs.append((n, 5, 'el catálogo debe ser de la tabla 13 (1, 3 o 9)'))
        if f[5] not in TABLA_5:
            obs.append((n, 6, f'la existencia {f[6]} no tiene tipo de existencia de la tabla 5: asígnelo en su rubro (Maestros › Rubros)'))
        if not f[6]:
            obs.append((n, 7, 'es obligatorio'))
        _alfa(obs, n, 7, f[6], 24)
        d = _fecha(f[9])
        if d is None or d >= fin:
            obs.append((n, 10, 'la fecha debe tener el formato DD/MM/AAAA y estar dentro del periodo'))
        if not re.fullmatch(r'\d{2}', f[10]):
            obs.append((n, 11, 'el tipo de comprobante debe tener 2 dígitos (tabla 10)'))
        elif f[13] in ('01', '02', '03', '04', '05', '06') and f[10] == '00':
            obs.append((n, 11, f'la operación {f[13]} exige el comprobante o la guía que la sustenta (no puede ser 00)'))
        for campo in (12, 13):
            if not f[campo - 1]:
                obs.append((n, campo, 'es obligatorio: si no existe, registre 0'))
            _alfa(obs, n, campo, f[campo - 1], 20)
        if f[13] not in TABLA_12:
            obs.append((n, 14, 'el tipo de operación debe ser de la tabla 12'))
        _texto(obs, n, 15, f[14], 80, True)
        if f[15] not in TABLA_6:
            obs.append((n, 16, f'la unidad {f[15]} no está en la tabla 6'))
        if f[16] not in ('1', '2', '3', '4', '5', '9'):
            obs.append((n, 17, 'el método de valuación debe ser de la tabla 14'))
        ok = True
        for campo in (18, 19, 21, 22, 24, 25):
            if not CANTIDAD.match(f[campo - 1]):
                obs.append((n, campo, 'cantidad o costo unitario: hasta 12 enteros y 8 decimales, con punto y sin comas de miles'))
                ok = False
        for campo in (20, 23, 26):
            if not IMPORTE_SIGNO.match(f[campo - 1]):
                obs.append((n, campo, 'el costo total debe tener 2 decimales, con punto y sin comas de miles'))
                ok = False
        if ok:
            v = [Decimal(x) for x in f[17:26]]
            for q, u, t, campo in ((v[0], v[1], v[2], 20), (v[3], v[4], v[5], 23), (v[6], v[7], v[8], 26)):
                if q and abs(q * u - t) > Decimal('0.01') * max(1, abs(q)):
                    obs.append((n, campo, 'el costo total no es la cantidad por el costo unitario'))
            clave = (f[3], f[6])
            if clave in saldos and f[13] != '16':
                q0, t0 = saldos[clave]
                if q0 + v[0] + v[3] != v[6] or abs(t0 + v[2] + v[5] - v[8]) > Decimal('0.01'):
                    obs.append((n, 24, 'el saldo final no es el saldo anterior más la entrada y menos la salida'))
            saldos[clave] = (v[6], v[8])
        if f[26] not in ('1', '8', '9'):
            obs.append((n, 27, 'el estado debe ser 1, 8 o 9'))
    return obs


def validar_activos(contenido: str, anio: str) -> list[tuple[int, int, str]]:
    """Estructura 7.1 (campos 1 a 37), registro anual."""
    obs: list[tuple[int, int, str]] = []
    fin, llaves = date(int(anio) + 1, 1, 1), set()
    for n, f in enumerate(_registros(contenido), 1):
        if f[0] is None:
            obs.append((n, 0, 'el registro no termina en «|»'))
            continue
        if len(f) != 37:
            obs.append((n, 0, f'tiene {len(f)} campos y la estructura pide 37'))
            continue
        if f[0] != f'{anio}0000':
            obs.append((n, 1, f'el periodo del registro anual debe ser {anio}0000'))
        _texto(obs, n, 2, f[1], 40, True)
        if not re.fullmatch(r'[AMC][A-Za-z0-9]{1,9}', f[2]):
            obs.append((n, 3, 'el correlativo debe tener de 2 a 10 caracteres y empezar con A, M o C'))
        if f[3] not in ('1', '3', '9'):
            obs.append((n, 4, 'el catálogo debe ser de la tabla 13 (1, 3 o 9)'))
        if not f[4]:
            obs.append((n, 5, 'es obligatorio'))
        _alfa(obs, n, 5, f[4], 24)
        if f[7] not in ('1', '2'):
            obs.append((n, 8, 'el tipo de activo fijo debe ser de la tabla 18'))
        if not re.fullmatch(r'\d{1,24}', f[8]):
            obs.append((n, 9, 'la cuenta debe ser numérica de hasta 24 dígitos'))
        if f[9] not in ('1', '2', '9'):
            obs.append((n, 10, 'el estado del activo debe ser de la tabla 19'))
        for campo, largo in ((11, 40), (12, 20), (13, 20), (14, 30)):
            _texto(obs, n, campo, f[campo - 1], largo, True)
        for campo in (*range(15, 24), *range(29, 37)):
            if not re.fullmatch(r'-?\d{1,12}\.\d{2}', f[campo - 1]):
                obs.append((n, campo, 'el importe debe tener 2 decimales, con punto y sin comas de miles'))
        for campo in (24, 25):
            d = _fecha(f[campo - 1])
            if d is None or d >= fin:
                obs.append((n, campo, 'la fecha debe tener el formato DD/MM/AAAA y no ser posterior al ejercicio'))
        if f[25] not in ('1', '2', '9'):
            obs.append((n, 26, 'el método de depreciación debe ser de la tabla 20'))
        if not f[26]:
            obs.append((n, 27, 'es obligatorio'))
        _alfa(obs, n, 27, f[26], 20)
        if not re.fullmatch(r'\d{1,3}\.\d{2}', f[27]) or Decimal(f[27] if re.fullmatch(r'\d{1,3}\.\d{2}', f[27]) else '0') > 100:
            obs.append((n, 28, 'el porcentaje debe ser ###.## entre 0 y 100'))
        if f[36] not in ('1', '8', '9'):
            obs.append((n, 37, 'el estado debe ser 1, 8 o 9'))
        if tuple(f[:5]) in llaves:
            obs.append((n, 0, 'repite la llave única (periodo, CUO, correlativo, catálogo y código del activo)'))
        llaves.add(tuple(f[:5]))
    return obs
