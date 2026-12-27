"""Auditoría preventiva, segunda parte (D-262): análisis de riesgo de los libros del PLE (TXT del Diario 5.1, Mayor 6.1, Compras 8.1 y
Ventas 14.1, de uno o varios meses) y del extracto bancario (CSV o TXT con encabezado). Seis revisiones con semáforo, según el prototipo
de la conversación de microapps (D-261):
  cuadre     Diario contra Mayor por periodo y cuenta (debe, haber y número de líneas) y Debe = Haber del Diario (art. 175 num. 10 CT).
  banc       comprobantes de compra desde S/ 2,000 o US$ 500 sin pago con medio bancarizado (campo 41), salvo notas de crédito.
  prov       proveedores marcados no habidos (campo 38), RUC 10 con compras altas y concentración en un solo proveedor.
  nc         notas de crédito con valor de exportación: confirmar la rectificación de la DAM.
  vd         base del Registro de Ventas contra el abono neto de la cuenta 70 del Diario por periodo (difieren más de 1 % o S/ 1).
  ban        cada abono del banco contra una venta (mismo total, emitida hasta 10 días después o 120 antes del abono) o, si no, contra un
             cargo a la cuenta 10 del Diario (±5 días); lo que no cruza queda sin sustento.
Exposición estimada: IGV más 29.5 % de impuesto a la renta sobre la base observada, sin multas ni intereses. Funciones puras."""
import re
from datetime import date
from decimal import Decimal, InvalidOperation

from app.contabilidad.ple_comparacion import filas

IGV, IR = Decimal('0.18'), Decimal('0.295')
CERO, Q = Decimal(0), Decimal('0.01')
MAX_DETALLE = 300
NOMBRE = {'diario': 'Diario', 'mayor': 'Mayor', 'compras': 'Compras', 'ventas': 'Ventas', 'extracto': 'extracto bancario'}


def g(f: list[str], i: int) -> str:
    return f[i].strip() if i < len(f) else ''


def num(v: str) -> Decimal:
    try:
        return Decimal(v.replace(',', '') or '0')
    except InvalidOperation:
        return CERO


def s(v: Decimal) -> str:
    return str(v.quantize(Q))


def miles(v: Decimal) -> str:
    """Importe para leer en un resumen: 91,500.00."""
    return f'{v.quantize(Q):,}'


def fecha(v: str) -> date | None:
    v = v.strip()
    m = re.match(r'^(\d{1,2})[/.-](\d{1,2})[/.-](\d{2,4})', v)
    try:
        if m:
            a = int(m[3])
            return date(a + 2000 if a < 100 else a, int(m[2]), int(m[1]))
        m = re.match(r'^(\d{4})-(\d{2})-(\d{2})', v)
        return date(int(m[1]), int(m[2]), int(m[3])) if m else None
    except ValueError:
        return None


def importe_banco(v: str) -> Decimal:
    """Importe del extracto: 1,234.56 o 1.234,56; negativo con signo, guion final o paréntesis; sin S/ ni US$."""
    t = re.sub(r'S/|US\$|\$|\s', '', str(v or ''))
    if not t:
        return CERO
    negativo = (t.startswith('(') and t.endswith(')')) or t.endswith('-') or t.startswith('-')
    t = t.strip('()-')
    t = t.replace('.', '').replace(',', '.') if re.search(r',\d{2}$', t) and not re.search(r'\.\d{2}$', t) else t.replace(',', '')
    try:
        n = Decimal(t)
    except InvalidOperation:
        return CERO
    return -abs(n) if negativo else n


def _partir(linea: str, sep: str) -> list[str]:
    if sep != ',':
        return [x.strip().strip('"') for x in linea.split(sep)]
    salida, campo, comillas = [], '', False
    for ch in linea:
        if ch == '"':
            comillas = not comillas
        elif ch == ',' and not comillas:
            salida.append(campo.strip()); campo = ''
        else:
            campo += ch
    salida.append(campo.strip())
    return salida


def abonos(texto: str) -> list[dict] | None:
    """Abonos del extracto: la primera línea con «Fecha» es el encabezado; columnas Fecha, Descripción, Abono (o Monto con signo, o Cargo
    aparte) y N.° de operación. None si no hay encabezado."""
    lineas = [x for x in texto.splitlines() if x.strip()]
    h = next((i for i, x in enumerate(lineas) if re.search('fecha', x, re.IGNORECASE)), None)
    if h is None:
        return None
    sep = max(['|', '\t', ';', ','], key=lambda c: len(lineas[h].split(c)))
    cab = _partir(lineas[h], sep)
    col = lambda patron: next((i for i, x in enumerate(cab) if re.search(patron, x, re.IGNORECASE)), -1)
    i_f, i_d = col('fecha'), col('descr|glosa|concepto|detalle|referencia')
    i_a, i_m, i_o = col('abono|haber|cr[eé]dito|ingreso|dep[oó]sito'), col('^(monto|importe)'), col('operaci|n[uú]m.*op|nro.*op')
    if i_a < 0 and i_m < 0:
        return []
    salida = []
    for linea in lineas[h + 1:]:
        f = _partir(linea, sep)
        fe = fecha(g(f, i_f))
        m = importe_banco(g(f, i_a)) if i_a >= 0 else importe_banco(g(f, i_m))
        if fe and m > 0:
            salida.append({'fecha': fe, 'descripcion': g(f, i_d) if i_d >= 0 else '', 'operacion': g(f, i_o) if i_o >= 0 else '', 'importe': m})
    return salida


def _cuadre(dia, may):
    bal: dict[str, list[Decimal]] = {}
    for f in dia:
        b = bal.setdefault(g(f, 0)[:6], [CERO, CERO])
        b[0] += num(g(f, 17)); b[1] += num(g(f, 18))
    desc = [{'periodo': p, 'debe': s(d), 'haber': s(h)} for p, (d, h) in sorted(bal.items()) if d != h]

    def agrupar(regs):
        m: dict[tuple, list] = {}
        for f in regs:
            o = m.setdefault((g(f, 0)[:6], g(f, 3)), [CERO, CERO, 0])
            o[0] += num(g(f, 17)); o[1] += num(g(f, 18)); o[2] += 1
        return m
    difs = []
    if may:
        a, b = agrupar(dia), agrupar(may)
        for k in sorted(set(a) | set(b)):
            x, y = a.get(k, [CERO, CERO, 0]), b.get(k, [CERO, CERO, 0])
            if x != y:
                difs.append({'periodo': k[0], 'cuenta': k[1], 'debe_diario': s(x[0]), 'debe_mayor': s(y[0]), 'haber_diario': s(x[1]), 'haber_mayor': s(y[1]),
                             'lineas_diario': x[2], 'lineas_mayor': y[2]})
    if may:
        resumen = (f'{len(difs)} cuentas-periodo con diferencia entre Diario y Mayor' if difs else 'Diario y Mayor coinciden cuenta por cuenta')
    else:
        resumen = 'Falta el Mayor para cruzar'
    resumen += f' · {len(desc)} periodo(s) con Debe distinto de Haber en el Diario' if desc else (' · el Diario cuadra Debe = Haber' if not may else '')
    estado = 'rojo' if difs or desc else 'verde' if may else 'ambar'
    return {'id': 'cuadre', 'titulo': 'Cuadre Diario – Mayor', 'estado': estado, 'resumen': resumen, 'exposicion': '0.00', 'base': '0.00',
            'nota': 'Riesgo de multa (art. 175 num. 10 del Código Tributario)', 'periodos_descuadrados': desc, 'detalle': difs}


def _base(f):
    return num(g(f, 13)) + num(g(f, 15)) + num(g(f, 17)) + num(g(f, 19))


def _igv(f):
    return num(g(f, 14)) + num(g(f, 16))


def _bancarizacion(com):
    obs = []
    for f in com:
        total, tc = abs(num(g(f, 23))), num(g(f, 25))
        en_dolares = g(f, 24).upper() == 'USD' and tc > 0
        if (total / tc >= 500 if en_dolares else total >= 2000) and g(f, 40) != '1' and g(f, 5) != '07':
            obs.append(f)
    b, i = sum((_base(f) for f in obs), CERO), sum((_igv(f) for f in obs), CERO)
    return {'id': 'banc', 'titulo': 'Bancarización', 'estado': 'ambar' if obs else 'verde',
            'resumen': f'{len(obs)} comprobantes desde S/ 2,000 o US$ 500 sin indicador de medio de pago' if obs else 'Todos los comprobantes desde el umbral tienen medio de pago',
            'exposicion': s(i + b * IR), 'base': s(b), 'nota': 'Sin medio de pago no hay crédito fiscal ni gasto (Ley 28194)',
            'detalle': [{'proveedor': g(f, 12) or g(f, 11), 'comprobante': f'{g(f, 5)} {g(f, 6)}-{g(f, 8)}', 'fecha': g(f, 3), 'total': s(num(g(f, 23))),
                         'moneda': g(f, 24) or 'PEN', 'igv': s(_igv(f))} for f in obs]}


def _proveedores(com, umbral_ruc10: Decimal, concentracion: Decimal):
    pv: dict[str, dict] = {}
    for f in com:
        o = pv.setdefault(g(f, 11) or '(sin RUC)', {'nombre': g(f, 12), 'base': CERO, 'igv': CERO, 'comprobantes': 0, 'no_habido': False})
        o['base'] += _base(f); o['igv'] += _igv(f); o['comprobantes'] += 1
        o['no_habido'] = o['no_habido'] or g(f, 37) == '1'
    total = sum((o['base'] for o in pv.values()), CERO)
    filas_ = []
    for ruc, o in sorted(pv.items(), key=lambda x: (-x[1]['base'], x[0])):
        senales = []
        if o['no_habido']:
            senales.append('Marcado no habido (error tipo 2)')
        if ruc.startswith('10') and o['base'] >= umbral_ruc10:
            senales.append('RUC 10 con compras altas')
        if total and o['base'] / total * 100 >= concentracion:
            senales.append(f"Concentra {round(o['base'] / total * 100)} % de las compras")
        filas_.append({'ruc': ruc, 'proveedor': o['nombre'], 'comprobantes': o['comprobantes'], 'base': s(o['base']), 'igv': s(o['igv']), 'senales': senales,
                       '_nh': o['no_habido'], '_b': o['base'], '_i': o['igv']})
    obs = [x for x in filas_ if x['senales']]
    nh_b, nh_i = sum((x['_b'] for x in filas_ if x['_nh']), CERO), sum((x['_i'] for x in filas_ if x['_nh']), CERO)
    hay_nh = any(x['_nh'] for x in filas_)
    for x in filas_:
        del x['_nh'], x['_b'], x['_i']
    return {'id': 'prov', 'titulo': 'Proveedores observados', 'estado': 'rojo' if hay_nh else 'ambar' if obs else 'verde',
            'resumen': f'{len(obs)} de {len(filas_)} proveedores con señales' if obs else f'Sin señales en {len(filas_)} proveedores',
            'exposicion': s(nh_i + nh_b * IR), 'base': s(nh_b), 'nota': f'Compras del periodo: S/ {miles(total)} de base; confirmar cada RUC en la Consulta RUC',
            'detalle': filas_}


def _notas_exportacion(ven):
    nc = [f for f in ven if g(f, 5) == '07' and num(g(f, 12)) != 0]
    return {'id': 'nc', 'titulo': 'Notas de crédito de exportación', 'estado': 'ambar' if nc else 'verde',
            'resumen': f'{len(nc)} nota(s) de crédito sobre exportaciones: confirmar la rectificación de la DAM' if nc else 'Sin notas de crédito sobre exportaciones',
            'exposicion': '0.00', 'base': '0.00', 'nota': 'Riesgo de multa aduanera',
            'detalle': [{'nota_credito': f'{g(f, 6)}-{g(f, 7)}', 'fecha': g(f, 3), 'modifica': f'{g(f, 28)} {g(f, 29)}-{g(f, 30)}', 'cliente': g(f, 11) or g(f, 10),
                         'valor_exportacion': s(num(g(f, 12)))} for f in nc]}


def _ventas_70(ven, dia):
    vp: dict[str, Decimal] = {}
    dp: dict[str, Decimal] = {}
    for f in ven:
        p = g(f, 0)[:6]
        vp[p] = vp.get(p, CERO) + sum((num(g(f, i)) for i in (12, 13, 14, 17, 18)), CERO)
    for f in dia:
        if g(f, 3).startswith('70'):
            p = g(f, 0)[:6]
            dp[p] = dp.get(p, CERO) + num(g(f, 18)) - num(g(f, 17))
    filas_, malos = [], 0
    for p in sorted(set(vp) | set(dp)):
        v, d = vp.get(p, CERO), dp.get(p, CERO)
        difiere = abs(v - d) > max(Decimal(1), abs(v) * Decimal('0.01'))
        malos += difiere
        filas_.append({'periodo': p, 'registro_ventas': s(v), 'cuenta_70': s(d), 'diferencia': s(d - v), 'difiere': difiere})
    return {'id': 'vd', 'titulo': 'Ventas registradas contra cuenta 70', 'estado': 'ambar' if malos else 'verde',
            'resumen': f'{malos} periodo(s) donde el Registro de Ventas y la cuenta 70 del Diario difieren más de 1 %' if malos else 'El Registro de Ventas coincide con la cuenta 70 del Diario',
            'exposicion': '0.00', 'base': '0.00', 'nota': 'Referencial: depende del plan de cuentas', 'detalle': filas_}


def _abonos(ban, ven, dia, moneda: str, tipo_cambio: Decimal):
    en_dolares = moneda == 'USD'
    tol = Decimal('0.02') if en_dolares else Decimal('0.005')
    ok = lambda a, b: abs(a - b) <= max(Decimal('0.5'), a * tol)
    vv = [{'fecha': fecha(g(f, 3)), 'total': abs(num(g(f, 24))), 'f': f, 'usado': False} for f in ven if g(f, 5) != '07']
    db = [{'fecha': fecha(g(f, 14) or g(f, 12)), 'total': num(g(f, 17)), 'f': f, 'usado': False} for f in dia if re.match(r'^10[1-9]', g(f, 3)) and num(g(f, 17)) > 0]
    vv, db = [x for x in vv if x['fecha']], [x for x in db if x['fecha']]
    res = []
    for a in sorted(ban, key=lambda x: x['fecha']):
        soles = (a['importe'] * tipo_cambio).quantize(Q) if en_dolares else a['importe']
        fila = {'fecha': a['fecha'].strftime('%d/%m/%Y'), 'descripcion': a['descripcion'], 'operacion': a['operacion'], 'abono': s(a['importe']), 'soles': s(soles)}
        v = next((x for x in vv if not x['usado'] and ok(soles, x['total']) and -10 <= (a['fecha'] - x['fecha']).days <= 120), None)
        if v:
            v['usado'] = True
            res.append({**fila, 'resultado': 'venta', 'cruce': f"{g(v['f'], 5)} {g(v['f'], 6)}-{g(v['f'], 7)} · {g(v['f'], 11)}"})
            continue
        d = next((x for x in db if not x['usado'] and ok(soles, x['total']) and abs((a['fecha'] - x['fecha']).days) <= 5), None)
        if d:
            d['usado'] = True
            res.append({**fila, 'resultado': 'contabilidad', 'cruce': f"Asiento {g(d['f'], 1)} · cuenta {g(d['f'], 3)} · {g(d['f'], 15)}"})
            continue
        res.append({**fila, 'resultado': 'sin_sustento', 'cruce': ''})
    sin = [x for x in res if x['resultado'] == 'sin_sustento']
    solo = [x for x in res if x['resultado'] == 'contabilidad']
    t_sin, t_tot = sum((Decimal(x['soles']) for x in sin), CERO), sum((Decimal(x['soles']) for x in res), CERO)
    base = (t_sin / Decimal('1.18')).quantize(Q)
    return {'id': 'ban', 'titulo': 'Abonos bancarios', 'estado': 'rojo' if sin else 'ambar' if solo else 'verde',
            'resumen': f'{len(res)} abono(s) por S/ {miles(t_tot)}: {len(res) - len(sin) - len(solo)} cruzan con ventas, {len(solo)} solo con la contabilidad, '
                       f'{len(sin)} sin sustento (S/ {miles(t_sin)})',
            'exposicion': s(base * IGV + base * IR), 'base': s(base),
            'nota': 'Lo sin sustento puede tratarse como ingreso omitido; se toma como precio con IGV' + ('' if ven else '. Falta el Registro de Ventas para el cruce principal'),
            'detalle': res}


def analizar(libros: dict[str, list[str]], extracto: str | None, moneda: str = 'PEN', tipo_cambio: Decimal = Decimal(1),
             umbral_ruc10: Decimal = Decimal(100000), concentracion: Decimal = Decimal(20)) -> dict:
    """Semáforo general, exposición estimada y las revisiones que permiten los archivos recibidos (cada detalle hasta 300 filas)."""
    reg = {k: [f for t in libros.get(k, []) for f in filas(t) if len(f) >= 4] for k in ('diario', 'mayor', 'compras', 'ventas')}
    dia, may, com, ven = reg['diario'], reg['mayor'], reg['compras'], reg['ventas']
    avisos, ban = [], []
    if extracto is not None:
        leidos = abonos(extracto)
        if leidos is None:
            avisos.append('el extracto no tiene una fila de encabezado con la columna Fecha: no se cruzó')
        else:
            ban = leidos
    revisiones = []
    if dia:
        revisiones.append(_cuadre(dia, may))
    if com:
        revisiones += [_bancarizacion(com), _proveedores(com, umbral_ruc10, concentracion)]
    if ven:
        revisiones.append(_notas_exportacion(ven))
        if dia:
            revisiones.append(_ventas_70(ven, dia))
    if ban:
        revisiones.append(_abonos(ban, ven, dia, moneda, tipo_cambio))
    for r in revisiones:
        r['filas'] = len(r['detalle'])
        r['detalle'] = r['detalle'][:MAX_DETALLE]
    rojos, ambar = sum(r['estado'] == 'rojo' for r in revisiones), sum(r['estado'] == 'ambar' for r in revisiones)
    periodos = sorted({g(f, 0)[:6] for regs in reg.values() for f in regs})
    faltan = [NOMBRE[k] for k in ('diario', 'mayor', 'compras', 'ventas') if not reg[k]] + ([] if ban or extracto is not None else ['extracto bancario'])
    return {'semaforo': 'rojo' if rojos else 'ambar' if ambar else 'verde' if revisiones else 'sin_datos', 'rojos': rojos, 'ambar': ambar,
            'exposicion': s(sum((Decimal(r['exposicion']) for r in revisiones), CERO)), 'periodos': periodos,
            'registros': {k: len(v) for k, v in reg.items()} | {'abonos': len(ban)}, 'faltan': faltan, 'avisos': avisos, 'revisiones': revisiones}
