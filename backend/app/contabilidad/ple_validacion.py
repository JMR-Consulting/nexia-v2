"""Validación de los libros electrónicos 5.1, 5.3, 6.1, 7.1, 13.1 y del Libro de Inventarios y Balances (D-244, D-247, D-249) antes de llevarlos al PLE de SUNAT (D-244). Aplica las reglas del Anexo 2 de la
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
TABLA_13 = {'1', '3', '9'}
TABLA_14 = {'1', '2', '3', '4', '5', '9'}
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


# ---- D-249: Libro de Inventarios y Balances (3.1, 3.3 a 3.5, 3.7, 3.11 a 3.13, 3.17 y 3.20) ----
NOMBRE_3 = re.compile(r'^LE(\d{11})(\d{8})(03\d{4})(0[1-7])([012])([01])([12])1\.TXT$')
IMPORTE_3 = re.compile(r'^-?\d{1,12}\.\d{2}$')
CAMPOS_3 = {'030600': 12, '030800': 12, '030900': 9, '031500': 10, '031601': 6, '031602': 8, '030100': 5, '030200': 8, '031800': 5, '031900': 16, '032400': 5, '032500': 5, '030300': 9, '030400': 9, '030500': 9, '030700': 13, '031100': 10, '031200': 9, '031300': 10, '031700': 19, '032000': 5}
DOC_3 = {'030300': (4, 5, 6, 7), '030400': (4, 5, 6, 7), '030500': (4, 5, 6, 7), '031100': (5, 6, 8, None), '031200': (4, 5, 7, 6), '031300': (4, 5, 7, 6)}


def validar_nombre_libro3(archivo: str, ruc: str, fecha: str, libro: str, oportunidad: str, con_datos: bool) -> list[str]:
    m = NOMBRE_3.match(archivo)
    if not m:
        return [f'el nombre «{archivo}» no sigue la estructura LE + RUC + AAAAMMDD + libro + CC + O + I + M + 1 .TXT']
    obs = []
    if m[1] != ruc:
        obs.append('el RUC del nombre no es el de la empresa')
    if m[2] != fecha.replace('-', '') or m[3] != libro:
        obs.append('la fecha o el libro del nombre no coinciden con el contenido')
    if m[4] != oportunidad or (oportunidad == '01' and fecha[5:] != '12-31'):
        obs.append('la oportunidad 01 corresponde al balance al 31 de diciembre')
    if (m[6] == '1') != con_datos:
        obs.append('el indicador de contenido del nombre no coincide con el archivo')
    return obs


def _doc(obs: list, n: int, ct: int, cn: int, tipo: str, numero: str) -> None:
    if tipo not in DOCUMENTO:
        obs.append((n, ct, f'tipo de documento de identidad «{tipo}» no está en la tabla 2'))
        return
    largo, clase, fijo = DOCUMENTO[tipo]
    if (fijo and len(numero) != largo) or len(numero) > largo or not numero:
        obs.append((n, cn, f'el documento tipo {tipo} debe tener {"exactamente " if fijo else "hasta "}{largo} caracteres'))
    elif tipo == '6' and not ruc_valido(numero):
        obs.append((n, cn, 'el RUC no pasa el dígito verificador'))
    elif clase == 'N' and not numero.isdigit():
        obs.append((n, cn, 'el documento solo admite números'))
    if tipo == '0' and numero == '0':
        obs.append((n, cn, 'saldo sin tercero en el anexo del asiento: registre el cliente, proveedor o trabajador'))


# D-253: tabla 3 del Anexo 3 (entidades financieras) y tabla 4 (monedas que usa NEX.IA)
TABLA_3 = {'01', '02', '03', '05', '07', '08', '09', '11', '12', '16', '18', '22', '23', '25', '26', '29', '35', '37', '38', '39', '40', '41', '42',
           '43', '44', '45', '46', '47', '48', '49', '50', '51', '53', '54', '55', '56', '58', '99'}
TABLA_4 = {'PEN', 'USD', 'EUR'}


# ---- D-254: 3.6, 3.8, 3.9, 3.15, 3.16.1 y 3.16.2 ----
SEGUNDA_PARTE = ('030600', '030800', '030900', '031500', '031601', '031602')
TABLA_15 = {'01', '02', '03', '04', '05', '06', '07', '08', '09', '10', '99'}
TABLA_16 = {'01', '02', '03', '04'}
PORCENTAJE_3 = re.compile(r'^\d{1,3}\.\d{1,8}$')


def _comprobante_3(obs: list, n: int, campo: int, tipo: str, serie: str, numero: str) -> None:
    if not re.fullmatch(r'\d{2}', tipo):
        obs.append((n, campo, 'el tipo de comprobante va con dos dígitos (tabla 10; 00 si no hay comprobante)'))
    for c, v in ((campo + 1, serie), (campo + 2, numero)):
        if not v or len(v) > 20 or not re.fullmatch(r'[0-9A-Za-z-]+', v):
            obs.append((n, c, 'serie y número hasta 20 caracteres alfanuméricos («-» si no hay comprobante)'))


def _segunda_parte(obs: list, regs: list[list[str]], libro: str, limite: date, saldos=None, sin_titulo=None, capital=None, suscritas=None) -> None:
    """Reglas del 3.6, 3.8, 3.9, 3.15, 3.16.1 y 3.16.2 (campos ya contados y periodo y estado revisados)."""
    vistos, total, por_clase = set(), Decimal('0'), {'3': Decimal('0'), '4': Decimal('0')}
    for n, f in enumerate(regs, 1):
        if len(f) != CAMPOS_3[libro]:
            continue
        if libro in ('030600', '030800', '030900', '031500'):
            _texto(obs, n, 2, f[1], 40, True)
            if not re.fullmatch(r'[AMC]\d{1,9}', f[2]):
                obs.append((n, 3, 'el correlativo empieza con A, M o C'))
        if libro == '030600':
            _doc(obs, n, 4, 5, f[3], f[4])
            _texto(obs, n, 6, f[5], 100, True)
            _comprobante_3(obs, n, 7, f[6], f[7], f[8])
            d = _fecha(f[9])
            if d is None or d > limite:
                obs.append((n, 10, 'fecha DD/MM/AAAA no posterior a la del balance'))
            if not IMPORTE.match(f[10]):
                obs.append((n, 11, 'la provisión va positiva con dos decimales'))
            else:
                total += Decimal(f[10])
            clave = (f[1], f[2], f[3], f[4], f[7], f[8])
        elif libro == '031500':
            _comprobante_3(obs, n, 4, f[3], f[4], f[5])
            valida = re.fullmatch(r'(37|49)\d{0,22}', f[6])
            if not valida:
                obs.append((n, 7, 'la cuenta debe ser de la 37 o de la 49'))
            _texto(obs, n, 8, f[7], 40, True)
            if not IMPORTE.match(f[8]):
                obs.append((n, 9, 'el saldo va positivo con dos decimales'))
            elif valida:
                por_clase[f[6][0]] += Decimal(f[8])
            clave = (f[1], f[2], f[6], f[4], f[5])
        elif libro == '030800':
            _doc(obs, n, 4, 5, f[3], f[4])
            _texto(obs, n, 6, f[5], 60, True)
            if f[6] not in TABLA_15:
                obs.append((n, 7, 'el tipo de título no está en la tabla 15'))
            if not IMPORTE.match(f[7]) or Decimal(f[7]) == 0:
                obs.append((n, 8, 'el valor nominal va positivo con dos decimales'))
            if not re.fullmatch(r'[1-9]\d{0,11}', f[8]):
                obs.append((n, 9, 'la cantidad de títulos es un entero positivo de hasta 12 dígitos'))
            if not IMPORTE.match(f[9]) or not IMPORTE.match(f[10]):
                obs.append((n, 10, 'costo y desvalorización positivos con dos decimales'))
            clave = (f[1], f[2], f[3], f[4])
        elif libro == '030900':
            d = _fecha(f[3])
            if d is None or d > limite:
                obs.append((n, 4, 'fecha de inicio DD/MM/AAAA no posterior a la del balance'))
            if not re.fullmatch(r'34\d{0,22}', f[4]):
                obs.append((n, 5, 'la cuenta debe ser de la 34'))
            _texto(obs, n, 6, f[5], 40, True)
            if not IMPORTE.match(f[6]) or not IMPORTE.match(f[7]):
                obs.append((n, 7, 'valor contable y amortización positivos con dos decimales'))
            elif Decimal(f[7]) > Decimal(f[6]):
                obs.append((n, 8, 'la amortización acumulada no puede superar el valor contable'))
            clave = (f[1], f[2])
        elif libro == '031601':
            if not all(IMPORTE.match(v) for v in f[1:5]):
                obs.append((n, 2, 'importes positivos con dos decimales'))
                continue
            imp, vn, sus, pag = (Decimal(v) for v in f[1:5])
            if capital is not None and imp != Decimal(capital).quantize(Decimal('0.01')):
                obs.append((n, 2, 'el capital no es el saldo acreedor de la cuenta 50'))
            if not vn or not sus:
                obs.append((n, 3, 'registre el valor nominal y las acciones o participaciones en Contabilidad › Capital y accionistas'))
            elif (vn * sus).quantize(Decimal('0.01')) != imp:
                obs.append((n, 2, 'el capital no es el valor nominal por las acciones suscritas'))
            if pag > sus:
                obs.append((n, 5, 'las acciones pagadas no pueden superar a las suscritas'))
            clave = ('capital',)
        else:
            _doc(obs, n, 2, 3, f[1], f[2])
            if f[3] not in TABLA_16:
                obs.append((n, 4, 'el tipo de acción o participación no está en la tabla 16'))
            _texto(obs, n, 5, f[4], 60, True)
            if not re.fullmatch(r'[1-9]\d{0,11}', f[5]):
                obs.append((n, 6, 'el número de acciones es un entero positivo de hasta 12 dígitos'))
            else:
                total += Decimal(f[5])
            if not PORCENTAJE_3.match(f[6]):
                obs.append((n, 7, 'el porcentaje va con hasta 3 enteros y 8 decimales'))
            clave = (f[1], f[2], f[3])
        if clave in vistos:
            obs.append((n, 2, 'la llave única del registro se repite'))
        vistos.add(clave)
    if libro == '030600' and saldos is not None and total != (-saldos.get('19', Decimal('0'))).quantize(Decimal('0.01')):
        obs.append((0, 11, 'la suma de las provisiones no es el saldo acreedor de la cuenta 19'))
    if libro == '031500' and saldos is not None:
        if por_clase['3'] != saldos.get('37', Decimal('0')).quantize(Decimal('0.01')):
            obs.append((0, 9, 'la suma de la cuenta 37 no es su saldo deudor'))
        if por_clase['4'] != (-saldos.get('49', Decimal('0'))).quantize(Decimal('0.01')):
            obs.append((0, 9, 'la suma de la cuenta 49 no es su saldo acreedor'))
    if libro == '030800' and sin_titulo:
        obs.append((0, 7, f'cuentas 30 con saldo sin título registrado por emisor: {", ".join(sin_titulo[:10])} (regístrelos en Contabilidad › Capital, '
                          'accionistas e inversiones)'))
    if libro == '031602' and regs:
        if not suscritas:
            obs.append((0, 6, 'registre las acciones suscritas en Contabilidad › Capital, accionistas e inversiones'))
        elif total != Decimal(suscritas):
            obs.append((0, 6, 'la suma de las acciones de los accionistas no es el total de acciones suscritas'))


def _complementario(obs: list, regs: list[list[str]], libro: str, saldo_efectivo=None, patrimonio=None) -> None:
    """Reglas del 3.2, 3.18, 3.19, 3.24 y 3.25 (campos ya contados y periodo y estado revisados)."""
    from app.contabilidad import eeff_complementarios as comp
    if libro == '030200':
        neto, vistos = Decimal('0'), set()
        for n, f in enumerate(regs, 1):
            if len(f) != 8:
                continue
            if not re.fullmatch(r'10\d{1,22}', f[1]):
                obs.append((n, 2, 'la cuenta debe ser una divisionaria de la 10, desagregada al máximo nivel'))
            if f[1] in vistos:
                obs.append((n, 2, 'la cuenta va una sola vez'))
            vistos.add(f[1])
            if f[2] not in TABLA_3:
                obs.append((n, 3, 'registre la entidad financiera de la cuenta (tabla 3) y su número en Contabilidad › Cuentas de efectivo'))
            elif (f[2] == '99') != (f[3] == '-'):
                obs.append((n, 4, 'el efectivo (entidad 99) va con «-»; la cuenta de un banco, con su número'))
            elif not re.fullmatch(r'[0-9A-Za-z-]{1,30}', f[3]):
                obs.append((n, 4, 'número de cuenta de hasta 30 caracteres'))
            if f[4] not in TABLA_4:
                obs.append((n, 5, 'moneda fuera de la tabla 4'))
            if not IMPORTE.match(f[5]) or not IMPORTE.match(f[6]):
                obs.append((n, 6, 'saldo deudor y acreedor positivos con dos decimales'))
            elif Decimal(f[5]) and Decimal(f[6]):
                obs.append((n, 6, 'el saldo es deudor o acreedor, no ambos'))
            else:
                neto += Decimal(f[5]) - Decimal(f[6])
        if saldo_efectivo is not None and neto != Decimal(saldo_efectivo).quantize(Decimal('0.01')):
            obs.append((0, 6, 'la suma de las cuentas no es el saldo de la cuenta 10'))
        return
    catalogo = {'031800': comp.DIRECTO, '032400': comp.INTEGRALES, '032500': comp.INDIRECTO}.get(libro)
    codigos = {c for c, _, _ in catalogo} if catalogo else comp.CODIGOS_PATRIMONIO
    valores, vistos = {}, set()
    for n, f in enumerate(regs, 1):
        if len(f) != CAMPOS_3[libro]:
            continue
        if f[1] != '01':
            obs.append((n, 2, 'el catálogo debe ser 01 (tabla 22)'))
        if f[2] not in codigos:
            obs.append((n, 3, f'el rubro {f[2]} no está en la tabla 34 para este estado'))
        if f[2] in vistos:
            obs.append((n, 3, 'el rubro va una sola vez'))
        vistos.add(f[2])
        importes = f[3:-1]
        if not all(IMPORTE_3.match(x) for x in importes):
            obs.append((n, 4, 'importes con dos decimales, sin comas de miles'))
            continue
        if libro == '031900':
            if sum(Decimal(x) for x in importes[:-1]) != Decimal(importes[-1]):
                obs.append((n, 15, 'el total de la fila no es la suma de sus columnas'))
            valores[f[2]] = Decimal(importes[-1])
        else:
            valores[f[2]] = Decimal(importes[0])
    if not regs:
        return
    if catalogo:
        faltan = [c for c, _, _ in catalogo if c not in vistos]
        if faltan:
            obs.append((0, 3, f'faltan rubros del estado: {", ".join(faltan[:5])}'))
        for c, _, k in catalogo:
            if k and c in valores and valores[c] != sum((valores.get(x, Decimal('0')) for x in k), Decimal('0')):
                obs.append((0, 4, f'el total {c} no es la suma de sus rubros'))
    if libro in ('031800', '032500') and saldo_efectivo is not None and valores.get('3D04ST') != Decimal(saldo_efectivo).quantize(Decimal('0.01')):
        obs.append((0, 4, 'el efectivo al finalizar no es el saldo de la cuenta 10'))
    if libro == '031900' and patrimonio is not None and valores.get('4D02ST') != Decimal(patrimonio).quantize(Decimal('0.01')):
        obs.append((0, 15, 'el saldo final del patrimonio no es el total del patrimonio del Estado de Situación Financiera'))


def validar_libro3(contenido: str, libro: str, fecha: str, sin_rubro: list[str] | None = None, resultado=None, saldo_efectivo=None,
                   patrimonio=None, saldos=None, sin_titulo=None, capital=None, suscritas=None) -> list[tuple[int, int, str]]:
    """Reglas del Anexo 2 para el Libro de Inventarios y Balances a la fecha del balance (AAAA-MM-DD). Devuelve (registro, campo, observación)."""
    from app.contabilidad import eeff
    obs: list[tuple[int, int, str]] = []
    regs = _registros(contenido)
    p8, limite = fecha.replace('-', ''), date.fromisoformat(fecha)
    hojas = eeff.HOJAS_SITUACION | {c for c, _, k in eeff.SITUACION} if libro == '030100' else {c for c, _, k in eeff.RESULTADOS}
    vistos, valores, sumas = set(), {}, [Decimal('0')] * 19
    for n, f in enumerate(regs, 1):
        if len(f) != CAMPOS_3[libro]:
            obs.append((n, 0, f'tiene {len(f)} campos; la estructura {libro[1]}.{int(libro[2:4])} pide {CAMPOS_3[libro]}'))
            continue
        if f[0] != p8:
            obs.append((n, 1, 'el periodo debe ser la fecha del balance (AAAAMMDD)'))
        if f[-1] != '1':
            obs.append((n, len(f), 'el estado de la operación debe ser 1'))
        if libro in ('030200', '031800', '031900', '032400', '032500') or libro in SEGUNDA_PARTE:
            continue
        if libro in ('030100', '032000'):
            if f[1] != '01':
                obs.append((n, 2, 'el catálogo debe ser 01 (tabla 22)'))
            if f[2] not in hojas:
                obs.append((n, 3, f'el rubro {f[2]} no está en la tabla 34 para este estado'))
            if not IMPORTE_3.match(f[3]):
                obs.append((n, 4, 'importe con dos decimales, sin comas de miles'))
            else:
                valores[f[2]] = Decimal(f[3])
            if f[2] in vistos:
                obs.append((n, 3, 'el rubro va una sola vez'))
            vistos.add(f[2])
        elif libro == '031700':
            if not re.fullmatch(r'[1-9]\d', f[1]):
                obs.append((n, 2, 'la cuenta va a dos dígitos, como en el balance de la declaración anual'))
            if f[1] in vistos:
                obs.append((n, 2, 'la cuenta va una sola vez'))
            vistos.add(f[1])
            for c in range(2, 16):
                if not IMPORTE.match(f[c]):
                    obs.append((n, c + 1, 'importe positivo con dos decimales'))
                    break
            else:
                v = [Decimal(x) for x in f[2:16]]
                for c in range(14):
                    sumas[c] += v[c]
                if v[0] and v[1]:
                    obs.append((n, 3, 'saldo inicial deudor y acreedor son excluyentes'))
                if v[4] != v[0] + v[2] or v[5] != v[1] + v[3]:
                    obs.append((n, 7, 'las sumas del mayor deben ser el saldo inicial más los movimientos'))
                if v[6] - v[7] != v[4] - v[5] or (v[6] and v[7]):
                    obs.append((n, 9, 'el saldo debe ser la diferencia de las sumas del mayor, deudor o acreedor'))
                if v[10] + v[11] + v[12] + v[13] != v[6] + v[7]:
                    obs.append((n, 13, 'el saldo debe pasar a las cuentas de balance o al resultado por naturaleza'))
        elif libro == '030700':
            if f[1] not in TABLA_13:
                obs.append((n, 2, 'el catálogo no está en la tabla 13'))
            if f[2] not in TABLA_5:
                obs.append((n, 3, 'falta el tipo de existencia del rubro (tabla 5)'))
            _alfa(obs, n, 4, f[3], 24)
            _texto(obs, n, 7, f[6], 80, True)
            if f[7] not in TABLA_6:
                obs.append((n, 8, f'unidad de medida «{f[7]}» no está en la tabla 6'))
            if f[8] not in TABLA_14:
                obs.append((n, 9, 'método de valuación fuera de la tabla 14'))
            if not CANTIDAD.match(f[9]) or not CANTIDAD.match(f[10]) or not IMPORTE_SIGNO.match(f[11]):
                obs.append((n, 10, 'cantidad y costo unitario hasta 8 decimales; costo total con 2'))
            elif Decimal(f[9]) <= 0:
                obs.append((n, 10, 'la cantidad debe ser positiva'))
            elif abs(Decimal(f[9]) * Decimal(f[10]) - Decimal(f[11])) > Decimal('0.01') + Decimal(f[9]) * Decimal('0.00000001'):
                obs.append((n, 12, 'el costo total debe ser la cantidad por el costo unitario'))
            if (f[3]) in vistos:
                obs.append((n, 4, 'la existencia va una sola vez'))
            vistos.add(f[3])
        else:
            ct, cn, cnom, cf = DOC_3[libro]
            _texto(obs, n, 2, f[1], 40, True)
            if not re.fullmatch(r'[AMC]\d{1,9}', f[2]):
                obs.append((n, 3, 'el correlativo empieza con A, M o C'))
            _doc(obs, n, ct, cn, f[ct - 1], f[cn - 1])
            _texto(obs, n, cnom, f[cnom - 1], 100, True)
            if cf:
                d = _fecha(f[cf - 1])
                if d is None or d > limite:
                    obs.append((n, cf, 'fecha DD/MM/AAAA no posterior a la del balance'))
            if not IMPORTE_3.match(f[-2]):
                obs.append((n, len(f) - 1, 'monto con dos decimales'))
            clave = tuple(f[1:5]) if libro != '031100' else (f[1], f[2], f[3], f[4], f[5])
            if clave in vistos:
                obs.append((n, 2, 'la llave del registro (CUO, correlativo y tercero) se repite'))
            vistos.add(clave)
    if libro in ('030100', '032000') and regs:
        faltan = [c for c in hojas if c not in vistos] if libro == '032000' else [c for c, _, _ in eeff.SITUACION if c not in vistos]
        if faltan:
            obs.append((0, 3, f'faltan rubros del estado: {", ".join(sorted(faltan)[:5])}'))
        catalogo = eeff.SITUACION if libro == '030100' else eeff.RESULTADOS
        for c, _, k in catalogo:
            if k and c in valores and valores[c] != sum((valores.get(x, Decimal('0')) for x in k), Decimal('0')):
                obs.append((0, 4, f'el total {c} no es la suma de sus rubros'))
        if libro == '030100' and valores.get('1D020T') != valores.get('1D070T'):
            obs.append((0, 4, 'el total de activos no iguala al total de pasivo y patrimonio'))
        if libro == '032000' and resultado is not None and valores.get('2D07ST') != Decimal(resultado).quantize(Decimal('0.01')):
            obs.append((0, 4, 'la ganancia (pérdida) neta no es el resultado de los asientos'))
    if libro in ('030100', '032000') and sin_rubro:
        obs.append((0, 3, f'cuentas sin rubro asignado: {", ".join(sin_rubro[:10])} (asígnelas en Contabilidad › Rubros de los estados financieros)'))
    if libro in ('030200', '031800', '031900', '032400', '032500'):
        _complementario(obs, regs, libro, saldo_efectivo, patrimonio)
    if libro in SEGUNDA_PARTE:
        _segunda_parte(obs, regs, libro, limite, saldos, sin_titulo, capital, suscritas)
    if libro == '031700' and regs:
        if sumas[2] != sumas[3]:
            obs.append((0, 5, 'los movimientos del debe y del haber no cuadran'))
        if sumas[4] != sumas[5] or sumas[6] != sumas[7]:
            obs.append((0, 7, 'las sumas del mayor o los saldos no cuadran'))
        if sumas[10] - sumas[11] != sumas[13] - sumas[12]:
            obs.append((0, 13, 'el resultado de las cuentas de balance no iguala al resultado por naturaleza'))
    return obs
