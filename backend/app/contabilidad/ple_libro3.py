"""Libro de Inventarios y Balances del PLE (D-249, D-253): estructuras 3.1, 3.2, 3.3, 3.4, 3.5, 3.7, 3.11, 3.12, 3.13, 3.17, 3.18, 3.19,
3.20, 3.24 y 3.25 del Anexo 2 de la R.S. 286-2009/SUNAT, a una fecha de balance.

Nombre: LE + RUC + AAAAMMDD (fecha del balance) + libro + CC (oportunidad: 01 al 31 de diciembre, 07 libre propósito, entre otras) + O + I
+ M + 1. Campo 1: la fecha del balance (AAAAMMDD). Los saldos salen de los asientos de Contabilidad (contabilizados y extornados, con sus
extornos) hasta la fecha; el 3.7, del kárdex de la plataforma. Los detalles por tercero (3.3 a 3.5 y 3.11 a 3.13) van por comprobante
pendiente con el CUO y el correlativo del asiento que lo registró, como en el Libro Diario (5.1). El 3.17 va con las cuentas a dos dígitos
del balance de la declaración anual; transferencias y cancelaciones en cero, y las clases 6 a 9 en «resultado por naturaleza», cuya
diferencia es el resultado del 3.1 y del 3.20. El 3.2 va por cuenta 10 con su entidad financiera (tabla 3), número y moneda (tabla 4) y su
saldo deudor o acreedor. El 3.18, el 3.24 y el 3.25 tienen los cinco campos del 3.1 (periodo, catálogo, rubro, importe y estado) y el 3.19
los dieciséis de su estructura (rubro, once columnas del patrimonio, total y estado); sus importes salen de eeff_complementarios. Funciones
puras salvo los endpoints. D-254: el 3.6 (cuenta 19) y el 3.15 (cuentas 37 y 49) van por comprobante pendiente como los demás detalles,
con el tipo, la serie y el número del comprobante del índice (00 y «-» si no lo hay); el 3.8, por título registrado (cuenta 30 y emisor)
con su costo y desvalorización de los saldos con ese emisor en el anexo; el 3.16.1, con el saldo acreedor de la cuenta 50 y el valor
nominal y las acciones registrados, y el 3.16.2, por accionista con su porcentaje sobre las acciones suscritas. El 3.9 (intangibles) lo
emite Activo fijo (D-013)."""
import calendar
from datetime import date
from decimal import Decimal
from typing import Literal

from fastapi import APIRouter, Depends, Path, Query
from fastapi.responses import Response

from app.comun.errores import ErrorNegocio
from app.comun.sesion import token_actual
from app.contabilidad import eeff
from app.contabilidad import eeff_complementarios as comp
from app.contabilidad import ple_validacion as validacion_ple
from app.contabilidad import repositorio as repo
from app.contabilidad.ple import METODO, PREFIJO, alfanumerico, cantidad, contenido, fecha as ddmmaaaa, importe, texto
from app.db import transaccion
from app.plataforma import eventos

router = APIRouter(prefix='/api/contabilidad/ple/inventarios-balances', tags=['contabilidad'])
LIBROS = {'030100': 'Estado de Situación Financiera', '030200': 'Detalle del saldo de la cuenta 10 (efectivo y equivalentes de efectivo)', '030300': 'Detalle del saldo de las cuentas 12 y 13 (cuentas por cobrar comerciales)',
          '030400': 'Detalle del saldo de la cuenta 14 (personal, accionistas, directores y gerentes)',
          '030500': 'Detalle del saldo de las cuentas 16 y 17 (cuentas por cobrar diversas)', '030700': 'Detalle del saldo de las cuentas 20 y 21 (inventarios)',
          '031100': 'Detalle del saldo de la cuenta 41 (remuneraciones por pagar)', '031200': 'Detalle del saldo de las cuentas 42 y 43 (cuentas por pagar comerciales)',
          '031300': 'Detalle del saldo de las cuentas 46 y 47 (cuentas por pagar diversas)', '031700': 'Balance de Comprobación', '031800': 'Estado de Flujos de Efectivo - método directo',
          '031900': 'Estado de Cambios en el Patrimonio Neto', '032000': 'Estado de Resultados', '032400': 'Estado de Resultados Integrales',
          '032500': 'Estado de Flujos de Efectivo - método indirecto', '030600': 'Detalle del saldo de la cuenta 19 (estimación de cuentas de cobranza dudosa)',
          '030800': 'Detalle del saldo de la cuenta 30 (inversiones mobiliarias)', '031500': 'Detalle del saldo de las cuentas 37 y 49 (activo y pasivo diferido)',
          '031601': 'Detalle del saldo de la cuenta 50 (capital)', '031602': 'Estructura de la participación accionaria o de participaciones sociales'}
DETALLE = {'030600': ('19',), '031500': ('37', '49'), '030300': ('12', '13'), '030400': ('14',), '030500': ('16', '17'), '031100': ('41',), '031200': ('42', '43'), '031300': ('46', '47')}
LIBRO = Literal['030100', '030200', '030300', '030400', '030500', '030700', '031100', '031200', '031300', '031700', '031800', '031900', '032000',
                '032400', '032500', '030600', '030800', '031500', '031601', '031602']
EFECTIVO_SIN_BANCO = ('101', '102', '103')                     # caja, fondos fijos y efectivo en tránsito: entidad 99 y «-»
OPORTUNIDAD = Literal['01', '02', '03', '04', '05', '06', '07']
FECHA_RE = r'^20[0-9]{2}-(0[1-9]|1[0-2])-(0[1-9]|[12][0-9]|3[01])$'
CERO = Decimal('0.00')


def aaaammdd(f: str) -> str:
    return f.replace('-', '')


def estado(lineas: list[dict], f: str) -> list[list[str]]:
    """3.1 y 3.20: cada rubro de la tabla 34 (catálogo 01) con su importe, incluidos subtotales y totales."""
    return [[aaaammdd(f), '01', x['codigo'], importe(x['importe']), '1'] for x in lineas]


def comprobacion(cuentas: list[dict], f: str) -> list[list[str]]:
    """3.17: saldo inicial del ejercicio, movimientos, sumas del mayor, saldos, transferencias (cero), balance y resultado por naturaleza."""
    r = []
    for x in cuentas:
        ini, cargos, abonos = x['inicial'], x['cargos'], x['abonos']
        debe, haber = max(ini, CERO) + cargos, max(-ini, CERO) + abonos
        deudor, acreedor = max(debe - haber, CERO), max(haber - debe, CERO)
        balance = x['cuenta'][0] in '12345'
        r.append([aaaammdd(f), x['cuenta'], importe(max(ini, CERO)), importe(max(-ini, CERO)), importe(cargos), importe(abonos), importe(debe), importe(haber),
                  importe(deudor), importe(acreedor), importe(0), importe(0), importe(deudor if balance else 0), importe(acreedor if balance else 0),
                  importe(0 if balance else deudor), importe(0 if balance else acreedor), '', '', '1'])
    return r


def detalle(lineas: list[dict], libro: str, f: str) -> list[list[str]]:
    """Detalle por tercero y comprobante pendiente; el activo (12 a 17) con su saldo deudor y el pasivo (41 a 47) con su saldo acreedor."""
    r = []
    for x in lineas:
        monto = importe(x['saldo'] if x['cuenta'][0] == '1' else -x['saldo'])
        cuo, corr = x['asiento_id'], PREFIJO.get(x['origen'], 'M') + str(x['orden'])
        tipo = x['tipo_documento'] or '0'
        if libro in ('030600', '031500'):
            serie, _, num = (x.get('comprobante') or '').partition('-')
            cp = [x.get('tipo_comprobante') or '00', alfanumerico(serie, 20) or '-', alfanumerico(num, 20) or '-']
        numero = alfanumerico(x['numero_documento'], 15) or '0'
        nombre = texto(x['nombre'], 100) or 'SIN ANEXO'
        emision = ddmmaaaa(x['fecha'])
        if libro == '030600':
            r.append([aaaammdd(f), cuo, corr, tipo, numero, nombre, *cp, emision, importe(-x['saldo']), '1'])
        elif libro == '031500':
            r.append([aaaammdd(f), cuo, corr, *cp, x['cuenta'], texto(x.get('glosa'), 40) or '-', importe(x['saldo'] if x['cuenta'][0] == '3' else -x['saldo']), '1'])
        elif libro in ('030300', '030400', '030500'):
            r.append([aaaammdd(f), cuo, corr, tipo, numero, nombre, emision, monto, '1'])
        elif libro == '031100':
            r.append([aaaammdd(f), cuo, corr, x['cuenta'], tipo, numero, numero[:11], nombre, monto, '1'])
        elif libro == '031200':
            r.append([aaaammdd(f), cuo, corr, tipo, numero, emision, nombre, monto, '1'])
        else:
            r.append([aaaammdd(f), cuo, corr, tipo, numero, emision, nombre, x['cuenta'], monto, '1'])
    return r


def inventarios(existencias: list[dict], f: str) -> list[list[str]]:
    """3.7: bienes de las cuentas 20 y 21 con existencia a la fecha (catálogo 9, código propio), cantidad, costo unitario y total."""
    r = []
    for x in existencias:
        if x['cantidad'] <= 0:
            continue
        unit = (x['costo'] / x['cantidad']).quantize(Decimal('0.00000001'))
        r.append([aaaammdd(f), '9', x['tipo_existencia'] or '', alfanumerico(x['item'], 24), '', '', texto(x['descripcion'], 80), x['unidad'],
                  METODO.get(x['metodo_valuacion'], '1'), cantidad(x['cantidad']), cantidad(unit), importe(x['costo']), '1'])
    return r


def efectivo(saldos: dict[str, Decimal], cuentas: list[dict], f: str) -> list[list[str]]:
    """3.2: cada cuenta 10 con saldo a la fecha, con la entidad, número y moneda registrados para ella o para su prefijo más largo; la caja,
    los fondos fijos y el efectivo en tránsito sin registro van con la entidad 99, «-» y soles. Sin registro, la entidad queda vacía."""
    mapa = {c['cuenta']: c for c in cuentas}
    r = []
    for cuenta in sorted(c for c, s in saldos.items() if c.startswith('10') and s):
        dato = next((mapa[cuenta[:n]] for n in range(len(cuenta), 1, -1) if cuenta[:n] in mapa), None)
        if dato is None and cuenta.startswith(EFECTIVO_SIN_BANCO):
            dato = {'entidad': '99', 'numero': '-', 'moneda': 'PEN'}
        s = saldos[cuenta]
        r.append([aaaammdd(f), cuenta, dato['entidad'] if dato else '', dato['numero'] if dato else '', dato['moneda'] if dato else 'PEN',
                  importe(max(s, CERO)), importe(max(-s, CERO)), '1'])
    return r


def patrimonio(filas: list[dict], f: str) -> list[list[str]]:
    """3.19: rubro, once columnas del patrimonio, total de la fila y estado."""
    return [[aaaammdd(f), '01', x['codigo'], *[importe(x[c]) for c in comp.COLUMNAS], importe(x['total']), '1'] for x in filas]


def titulos(registrados: list[dict], saldos: list[dict], f: str) -> tuple[list[list[str]], list[str]]:
    """3.8: cada título registrado con saldo en su cuenta para su emisor; costo de la cuenta del título y desvalorización de su cuenta
    (saldo acreedor). Devuelve también las cuentas 30 con saldo de un emisor sin título registrado (o sin emisor en el anexo)."""
    mapa = {(x['cuenta'], x['anexo_id']): x for x in saldos}
    r, usados = [], set()
    for t in registrados:
        c = mapa.get((t['cuenta'], t['emisor_id']))
        d = mapa.get((t['cuenta_desvalorizacion'], t['emisor_id'])) if t['cuenta_desvalorizacion'] else None
        if c is None:
            continue
        usados.add((t['cuenta'], t['emisor_id']))
        if t['cuenta_desvalorizacion']:
            usados.add((t['cuenta_desvalorizacion'], t['emisor_id']))
        r.append([aaaammdd(f), c['asiento_id'], PREFIJO.get(c['origen'], 'M') + str(c['orden']), t['tipo_documento'], alfanumerico(t['numero_documento'], 15),
                  texto(t['nombre'], 60), t['tipo'], importe(t['valor_nominal']), str(int(t['cantidad'])), importe(c['saldo']),
                  importe(-d['saldo'] if d else 0), '1'])
    sin = sorted({x['cuenta'] for x in saldos if x['cuenta'].startswith('30') and (x['cuenta'], x['anexo_id']) not in usados})
    return r, sin


def capital(saldo_50: Decimal, datos: dict | None, f: str) -> list[list[str]]:
    """3.16.1: un registro con el capital (saldo acreedor de la cuenta 50), el valor nominal y las acciones suscritas y pagadas."""
    if not saldo_50 and not datos:
        return []
    d = datos or {'valor_nominal': 0, 'suscritas': 0, 'pagadas': 0}
    return [[aaaammdd(f), importe(saldo_50), importe(d['valor_nominal']), importe(d['suscritas']), importe(d['pagadas']), '1']]


def participacion(lista: list[dict], suscritas, f: str) -> list[list[str]]:
    """3.16.2: cada accionista o socio con el tipo de acción (tabla 16), sus acciones y el porcentaje sobre las suscritas (8 decimales)."""
    total = Decimal(suscritas or 0)
    return [[aaaammdd(f), x['tipo_documento'] or '0', alfanumerico(x['numero_documento'], 15) or '0', x['tipo'], texto(x['nombre'], 60) or '-',
             str(int(x['acciones'])), format((Decimal(x['acciones']) * 100 / total).quantize(Decimal('0.00000001')) if total else Decimal('0E-8'), 'f'), '1']
            for x in lista]


def capital_50(saldos: dict[str, Decimal]) -> Decimal:
    return -sum((v for c, v in saldos.items() if c.startswith('50')), CERO)


def complementarios(conn, f: str) -> dict:
    """Flujos de efectivo (directo e indirecto), cambios en el patrimonio y resultados integrales a la fecha."""
    inicio, fin = repo.saldos_inicio(conn, f), repo.saldos_cuentas(conn, f)
    anterior = f'{int(f[:4]) - 1}-12-31'
    mov = {k: fin.get(k, CERO) - inicio.get(k, CERO) for k in set(inicio) | set(fin)}
    resultado = -sum((v for c, v in mov.items() if c[0] in '6789'), CERO)
    asignacion = repo.rubros_flujo(conn) or [{'prefijo': p, 'cobro': c, 'pago': g} for p, c, g in comp.FLUJO_PCGE]
    caja = lambda saldos: sum((v for c, v in saldos.items() if c.startswith('10')), CERO)
    directo = comp.flujo_directo(repo.lineas_efectivo(conn, f), asignacion, caja(inicio), caja(fin))
    indirecto = comp.flujo_indirecto(directo['filas'], resultado, mov)
    filas_patrimonio = comp.cambios_patrimonio(repo.saldos_inicio(conn, anterior), repo.saldos_cuentas(conn, anterior), inicio, fin)
    total = {x['codigo']: x['importe'] for x in eeff.estados(fin, repo.rubros_eeff(conn))['situacion']}['1D07ST']
    return {'flujo_directo': directo['filas'], 'flujo_indirecto': indirecto['filas'], 'cambios_patrimonio': filas_patrimonio,
            'resultados_integrales': comp.resultados_integrales(resultado, mov),
            'cuadra': directo['cuadra'] and indirecto['cuadra'] and filas_patrimonio[-1]['total'] == total}


def nombre(ruc: str, f: str, libro: str, oportunidad: str, con_datos: bool) -> str:
    return f'LE{ruc}{aaaammdd(f)}{libro}{oportunidad}1{1 if con_datos else 0}11.TXT'


def _fecha(f: str) -> str:
    a, m, d = map(int, f.split('-'))
    if d > calendar.monthrange(a, m)[1]:
        raise ErrorNegocio(422, 'DATOS', 'la fecha del balance no existe')
    return date(a, m, d).isoformat()


def oportunidad_de(f: str, oportunidad: str | None) -> str:
    """Sin oportunidad indicada: 01 si es al 31 de diciembre; si no, 07 (libre propósito)."""
    return oportunidad or ('01' if f[5:] == '12-31' else '07')


def libro3(conn, f: str, libro: str) -> tuple[list[list[str]], str]:
    if not eventos.habilitado(conn, 'contabilidad', f):
        raise ErrorNegocio(403, 'MODULO', 'la empresa no tiene contratado el módulo Contabilidad')
    if libro in ('030100', '032000'):
        e = eeff.estados(repo.saldos_cuentas(conn, f), repo.rubros_eeff(conn))
        filas = estado(e['situacion'] if libro == '030100' else e['resultados'], f)
    elif libro == '031700':
        filas = comprobacion(repo.balance_anual(conn, f), f)
    elif libro == '030700':
        filas = inventarios(repo.existencias_al(conn, f), f)
    elif libro == '030200':
        filas = efectivo(repo.saldos_cuentas(conn, f), repo.cuentas_efectivo(conn), f)
    elif libro in ('031800', '031900', '032400', '032500'):
        c = complementarios(conn, f)
        filas = patrimonio(c['cambios_patrimonio'], f) if libro == '031900' else estado(
            c[{'031800': 'flujo_directo', '032400': 'resultados_integrales', '032500': 'flujo_indirecto'}[libro]], f)
    elif libro == '030800':
        filas = titulos_de(conn, f)[0]
    elif libro == '031601':
        filas = capital(capital_50(repo.saldos_cuentas(conn, f)), repo.capital(conn), f)
    elif libro == '031602':
        filas = participacion(repo.accionistas(conn), (repo.capital(conn) or {}).get('suscritas'), f)
    else:
        filas = detalle(repo.detalle_saldos(conn, f, DETALLE[libro]), libro, f)
    return filas, repo.empresa_actual(conn)['ruc']


def titulos_de(conn, f: str) -> tuple[list[list[str]], list[str]]:
    registrados = repo.titulos(conn)
    cuentas = sorted({c for c, v in repo.saldos_cuentas(conn, f).items() if c.startswith('30') and v}
                     | {x['cuenta'] for x in registrados} | {x['cuenta_desvalorizacion'] for x in registrados if x['cuenta_desvalorizacion']})
    return titulos(registrados, repo.saldos_por_anexo(conn, f, cuentas) if cuentas else [], f)


@router.get('/{fecha}/{libro}/validacion')
def validacion(fecha: str = Path(pattern=FECHA_RE), libro: LIBRO = Path(), oportunidad: OPORTUNIDAD | None = Query(default=None),
               token: str = Depends(token_actual)) -> dict:
    """Revisa el libro con las reglas del Anexo 2 antes de llevarlo al PLE de SUNAT: estructura, tablas y cuadres."""
    f = _fecha(fecha)
    o = oportunidad_de(f, oportunidad)
    with transaccion(token) as conn:
        filas, ruc = libro3(conn, f, libro)
        extra = {}
        if libro in ('030100', '032000', '031900'):
            e = eeff.estados(repo.saldos_cuentas(conn, f), repo.rubros_eeff(conn))
            extra = ({'sin_rubro': e['sin_rubro'], 'resultado': e['resultado_ejercicio']} if libro != '031900'
                     else {'patrimonio': {x['codigo']: x['importe'] for x in e['situacion']}['1D07ST']})
        if libro in ('030200', '031800', '032500'):
            extra = {'saldo_efectivo': sum((v for c, v in repo.saldos_cuentas(conn, f).items() if c.startswith('10')), CERO)}
        if libro in ('030600', '031500'):
            saldos = repo.saldos_cuentas(conn, f)
            extra = {'saldos': {p: sum((v for c, v in saldos.items() if c.startswith(p)), CERO) for p in DETALLE[libro]}}
        if libro == '030800':
            extra = {'sin_titulo': titulos_de(conn, f)[1]}
        if libro == '031601':
            extra = {'capital': capital_50(repo.saldos_cuentas(conn, f))}
        if libro == '031602':
            extra = {'suscritas': (repo.capital(conn) or {}).get('suscritas')}
    archivo = nombre(ruc, f, libro, o, bool(filas))
    obs = validacion_ple.validar_libro3(contenido(filas), libro, f, **extra)
    return {'libro': libro, 'nombre_libro': LIBROS[libro], 'fecha': f, 'oportunidad': o, 'archivo': archivo, 'registros': len(filas),
            'observaciones': [{'registro': 0, 'campo': 0, 'mensaje': m} for m in validacion_ple.validar_nombre_libro3(archivo, ruc, f, libro, o, bool(filas))]
            + [{'registro': n, 'campo': c, 'mensaje': m} for n, c, m in obs]}


@router.get('/{fecha}/{libro}')
def libro_electronico(fecha: str = Path(pattern=FECHA_RE), libro: LIBRO = Path(), oportunidad: OPORTUNIDAD | None = Query(default=None),
                      token: str = Depends(token_actual)):
    """Archivo de texto del libro a la fecha del balance para validarlo en el PLE de SUNAT."""
    f = _fecha(fecha)
    with transaccion(token) as conn:
        filas, ruc = libro3(conn, f, libro)
    return Response(contenido(filas).encode('latin-1', errors='replace'), media_type='text/plain; charset=iso-8859-1',
                    headers={'Content-Disposition': f'attachment; filename="{nombre(ruc, f, libro, oportunidad_de(f, oportunidad), bool(filas))}"'})
