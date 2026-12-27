"""Libros electrónicos del PLE (P-54, D-192): 5.1 Libro Diario, 5.3 Detalle del Plan Contable y 6.1 Libro Mayor, según el Anexo 2 de la
R.S. 286-2009/SUNAT (estructuras entregadas por Pablo el 07/12). Campos separados por «|», cada registro termina en «|».
Nombre: LE + RUC + AAAA + MM + 00 + libro + 00 + O (1, empresa operativa) + I (1 con información, 0 sin ella) + M (1, soles) + 1 (PLE).
El asiento de un comprobante de compra o de venta toma del índice de comprobantes de Contabilidad (D-146, sin leer las tablas de Compras y
Ventas, D-013) el tipo, la serie y el número (campos 10 a 12) y la fecha de emisión (campo 15), y lleva en el campo 20 el dato estructurado:
código del registro (140100 ventas, 080100 compras), periodo, CUO y correlativo, separados por «&» (D-198). Los demás asientos llevan el
documento interno (tabla 10: 00, otros) y el campo 20 vacío. Funciones puras salvo el endpoint."""
import re
from datetime import date
from decimal import Decimal
from typing import Literal

from fastapi import APIRouter, Depends, Path
from fastapi.responses import Response
from pydantic import BaseModel, ConfigDict, Field

from app.comun.errores import ErrorNegocio
from app.comun.sesion import token_actual
from app.contabilidad import ple_comparacion, ple_riesgos
from app.contabilidad import ple_validacion as validacion_ple
from app.contabilidad import repositorio as repo
from app.db import transaccion
from app.plataforma import eventos

router = APIRouter(prefix='/api/contabilidad/ple', tags=['contabilidad'])
LIBROS = {'050100': 'Libro Diario', '050300': 'Libro Diario - Detalle del Plan Contable', '060100': 'Libro Mayor',
          '130100': 'Registro del Inventario Permanente Valorizado', '080100': 'Registro de Compras', '140100': 'Registro de Ventas e Ingresos'}
PREFIJO = {'saldo_inicial': 'A', 'cierre': 'C'}                  # campo 3: A apertura, M movimientos o ajustes, C cierre


def texto(v, largo: int = 200) -> str:
    """Texto libre del PLE: sin «|», «/» ni «\\», sin saltos de línea y hasta el largo del campo."""
    return re.sub(r'\s+', ' ', re.sub(r'[|/\\]', ' ', str(v or ''))).strip()[:largo]


def alfanumerico(v, largo: int = 20) -> str:
    return re.sub(r'[^A-Za-z0-9(),.\- ]', '', str(v or '')).strip()[:largo]


def importe(v) -> str:
    return format(Decimal(v).quantize(Decimal('0.01')), 'f')


def fecha(d) -> str:
    return d.strftime('%d/%m/%Y')


REGISTRO = {'venta': '140100', 'compra': '080100'}


def estructurado(x: dict) -> str:
    """Campo 20: código del registro, campo 1 (periodo), campo 2 (CUO) y campo 3 (correlativo) del Registro de Ventas o de Compras."""
    if not x.get('comprobante_lado'):
        return ''
    return '&'.join([REGISTRO[x['comprobante_lado']], x['comprobante_periodo'].replace('-', '') + '00', x['asiento_id'],
                     PREFIJO.get(x['origen'], 'M') + str(x['primera'])])


def registro(x: dict, periodo: str) -> list[str]:
    """Una línea de asiento como registro de las estructuras 5.1 y 6.1 (campos 1 a 21)."""
    persona = x['anexo_tipo'] in ('tercero', 'trabajador') and x['tipo_documento']
    if x.get('comprobante'):
        serie, _, numero = x['comprobante'].partition('-')
        tipo, emision = x['comprobante_tipo'], x['comprobante_fecha']
    else:
        serie, numero, tipo, emision = x['serie'], x['numero'], '00', x['fecha']
    return [periodo.replace('-', '') + '00', x['asiento_id'], PREFIJO.get(x['origen'], 'M') + str(x['orden']), x['cuenta'], '', alfanumerico(x['centro_costo'], 24),
            x['moneda'], x['tipo_documento'] if persona else '', alfanumerico(x['numero_documento'], 15) if persona else '', tipo,
            alfanumerico(serie), alfanumerico(numero) or x['asiento_id'][:20], fecha(x['fecha']), '', fecha(emision), texto(x['glosa']) or 'Asiento',
            '', importe(x['cargo']), importe(x['abono']), estructurado(x), '1']


def plan(x: dict, periodo: str) -> list[str]:
    """Una cuenta como registro de la estructura 5.3 (tabla 17: 01, Plan Contable General Empresarial)."""
    return [periodo.replace('-', '') + '00', x['codigo'], texto(x['nombre'], 100), '01', '', '', '', '1']


# ---- 13.1 Registro del Inventario Permanente Valorizado (D-247) ----
COMPRA = ('FC', 'BC', 'RCP', 'LQA', 'IHL')              # ingresos que son compras (tabla 12: 02)
PRODUCCION = ('CSA', 'CPA', 'LOP', 'LTX')                # ingresos que son producción terminada (19): cosecha, cierre de proceso, OP, liquidación textil
METODO = {'promedio': '1', 'identificacion_especifica': '5'}   # tabla 14
COMPROBANTE_OPERACION = ('01', '02', '03', '04', '05', '06')


def operacion(x: dict) -> str:
    """Tabla 12 del anexo 3: tipo de operación del movimiento del kárdex según su tipo y el documento que lo originó."""
    t, td = x['tipo'], x['tipo_documento']
    if t == 'transferencia':
        return '21' if x['entra'] else '11'
    if t == 'ingreso':
        return '16' if td == 'SII' else '02' if td in COMPRA else '19' if td in PRODUCCION else '24' if td in ('NCV', 'BJV') else '99'   # D-248: la baja de la factura reingresa el bien
    return {'venta': '01', 'consumo': '10', 'ajuste_mas': '28', 'ajuste_menos': '28', 'perdida': '13', 'compensacion': '25',
            'devolucion': '20', 'custodia': '31' if x['entra'] else '32'}.get(t, '99')


def cantidad(v) -> str:
    return format(Decimal(v).quantize(Decimal('0.00000001')), 'f')


def inventario(movimientos: list[dict], almacenes: list[str], periodo: str) -> list[list[str]]:
    """Registros 13.1 del periodo: por almacén y bien con saldo o movimiento, la primera tupla es el saldo inicial y luego cada movimiento
    del mes con el saldo que deja. Campo 4: 0000 (domicilio fiscal) más el correlativo del almacén. Salidas en negativo (campos 21 y 23)."""
    p, desde, inicio = periodo.replace('-', '') + '00', periodo + '-01', f'01/{periodo[5:]}/{periodo[:4]}'
    grupos: dict[tuple, list[dict]] = {}
    for x in movimientos:
        grupos.setdefault((x['almacen'], x['item']), []).append(x)
    filas_, n = [], 0
    unitario = lambda c, q: (c / q).quantize(Decimal('0.00000001')) if q else Decimal('0')
    for (almacen, item), movs in sorted(grupos.items()):
        previos = [x for x in movs if x['fecha'].isoformat() < desde]
        q = sum((x['cantidad'] if x['entra'] else -x['cantidad'] for x in previos), Decimal('0'))
        c = sum((x['costo'] if x['entra'] else -x['costo'] for x in previos), Decimal('0.00'))
        del_mes = [x for x in movs if x['fecha'].isoformat() >= desde]
        if not del_mes and not q and not c:
            continue
        b, establecimiento = movs[0], '0000' + f'{almacenes.index(almacen) + 1:03d}'
        comun = ['9', b['tipo_existencia'] or '', alfanumerico(item, 24), '', '']
        bien = [texto(b['descripcion'], 80), b['unidad'], METODO.get(b['metodo_valuacion'], '1')]
        n += 1
        filas_.append([p, f'SI-{periodo}-{alfanumerico(almacen, 10)}', f'A{n}', establecimiento, *comun, inicio, '00', '0', '0', '16', *bien,
                       cantidad(q), cantidad(unitario(c, q)), importe(c), cantidad(0), cantidad(0), importe(0), cantidad(q), cantidad(unitario(c, q)),
                       importe(c), '1'])
        for x in del_mes:
            n += 1
            op = operacion(x)
            if x.get('comprobante'):
                tipo, (serie, _, numero) = x['comprobante_tipo'], x['comprobante'].partition('-')
            elif x.get('guia') and op in COMPROBANTE_OPERACION:
                tipo, (serie, _, numero) = '09', x['guia'].partition('-')
            else:
                tipo, serie, numero = '00', x['serie'] or '0', x['numero'] or '0'
            unit = unitario(x['costo'], x['cantidad'])
            if x['entra']:
                q, c = q + x['cantidad'], c + x['costo']
                mov = [cantidad(x['cantidad']), cantidad(unit), importe(x['costo']), cantidad(0), cantidad(0), importe(0)]
            else:
                q, c = q - x['cantidad'], c - x['costo']
                mov = [cantidad(0), cantidad(0), importe(0), cantidad(-x['cantidad']), cantidad(unit), importe(-x['costo'])]
            filas_.append([p, x['asiento_id'] or x['documento_id'], f'M{n}', establecimiento, *comun, fecha(x['fecha']), tipo,
                           alfanumerico(serie) or '0', alfanumerico(numero) or '0', op, *bien, *mov, cantidad(q), cantidad(unitario(c, q)), importe(c), '1'])
    return filas_


def contenido(filas: list[list[str]]) -> str:
    return ''.join('|'.join(f) + '|\r\n' for f in filas)


def nombre(ruc: str, periodo: str, libro: str, con_datos: bool) -> str:
    return f"LE{ruc}{periodo[:4]}{periodo[5:]}00{libro}001{1 if con_datos else 0}11.TXT"


def _libro(conn, periodo: str, libro: str) -> tuple[list[list[str]], str]:
    if not eventos.habilitado(conn, 'contabilidad', f'{periodo}-01'):
        raise ErrorNegocio(403, 'MODULO', 'la empresa no tiene contratado el módulo Contabilidad')
    if libro == '050300':
        filas = [plan(x, periodo) for x in repo.plan_ple(conn)]
    elif libro == '130100':
        a, m = int(periodo[:4]), int(periodo[5:])
        filas = inventario(repo.kardex_ple(conn, f'{a + (m == 12)}-{m % 12 + 1:02d}-01'), repo.almacenes_ple(conn), periodo)
    else:
        lineas = repo.lineas_ple(conn, periodo)
        if libro == '060100':
            lineas.sort(key=lambda x: (x['cuenta'], x['fecha'], x['asiento_id'], x['orden']))
        filas = [registro(x, periodo) for x in lineas]
    return filas, repo.empresa_actual(conn)['ruc']


@router.get('/{periodo}/{libro}/validacion')
def validacion(periodo: str = Path(pattern=r'^[0-9]{4}-(0[1-9]|1[0-2])$'), libro: Literal['050100', '050300', '060100', '130100'] = Path(),
               token: str = Depends(token_actual)) -> dict:
    """Revisa el libro con las reglas del Anexo 2 antes de llevarlo al PLE de SUNAT (D-244): lo que el programa de SUNAT rechazaría."""
    with transaccion(token) as conn:
        filas, ruc = _libro(conn, periodo, libro)
        cuentas = {x['codigo'] for x in repo.plan_ple(conn)} if libro != '050300' else set()
    texto_libro, archivo = contenido(filas), nombre(ruc, periodo, libro, bool(filas))
    obs = (validacion_ple.validar_plan(texto_libro, periodo) if libro == '050300' else validacion_ple.validar_inventario(texto_libro, periodo)
           if libro == '130100' else validacion_ple.validar_diario(texto_libro, periodo, cuentas))
    return {'libro': libro, 'nombre_libro': LIBROS[libro], 'periodo': periodo, 'archivo': archivo, 'registros': len(filas),
            'observaciones': [{'registro': 0, 'campo': 0, 'mensaje': m} for m in validacion_ple.validar_nombre(archivo, ruc, periodo, libro, bool(filas))]
            + [{'registro': n, 'campo': c, 'mensaje': m} for n, c, m in obs]}


@router.get('/{periodo}/{libro}')
def libro_electronico(periodo: str = Path(pattern=r'^[0-9]{4}-(0[1-9]|1[0-2])$'), libro: Literal['050100', '050300', '060100', '130100'] = Path(),
                      token: str = Depends(token_actual)):
    """Archivo de texto del libro electrónico del periodo para validarlo en el PLE de SUNAT."""
    with transaccion(token) as conn:
        filas, ruc = _libro(conn, periodo, libro)
    return Response(contenido(filas).encode('latin-1', errors='replace'), media_type='text/plain; charset=iso-8859-1',
                    headers={'Content-Disposition': f'attachment; filename="{nombre(ruc, periodo, libro, bool(filas))}"'})


class Comparacion(BaseModel):
    """D-261: el TXT presentado a SUNAT y, si el libro no lo genera el sistema o se audita otro sistema, el TXT de hoy."""
    model_config = ConfigDict(extra='forbid')
    presentado: str = Field(max_length=10_000_000)
    actual: str | None = Field(default=None, max_length=10_000_000)
    periodo_anotacion: str = Field(pattern=r'^[0-9]{4}-(0[1-9]|1[0-2])$')


@router.post('/{periodo}/{libro}/comparacion')
def comparacion(datos: Comparacion, periodo: str = Path(pattern=r'^[0-9]{4}-(0[1-9]|1[0-2])$'),
                libro: Literal['050100', '060100', '080100', '140100'] = Path(), token: str = Depends(token_actual)) -> dict:
    """Auditoría preventiva (D-261): el libro presentado en el PLE contra el de hoy, con las líneas de ajuste listas con su indicador.
    Sin TXT de hoy, el Diario y el Mayor salen del sistema; las Compras y las Ventas se llevan en el SIRE y piden el TXT."""
    if datos.periodo_anotacion <= periodo:
        raise ErrorNegocio(422, 'DATOS', 'el periodo de anotación debe ser posterior al periodo del libro')
    if datos.actual is None and libro in ('080100', '140100'):
        raise ErrorNegocio(422, 'DATOS', f'el sistema no genera el {LIBROS[libro]}: adjunte el TXT de hoy')
    with transaccion(token) as conn:
        if datos.actual is None:
            filas, _ = _libro(conn, periodo, libro)
            actual, origen = contenido(filas), 'sistema'
        else:
            if not eventos.habilitado(conn, 'contabilidad', f'{periodo}-01'):
                raise ErrorNegocio(403, 'MODULO', 'la empresa no tiene contratado el módulo Contabilidad')
            actual, origen = datos.actual, 'archivo'
    return {'libro': libro, 'nombre_libro': LIBROS[libro], 'periodo': periodo, 'periodo_anotacion': datos.periodo_anotacion, 'origen_actual': origen,
            **ple_comparacion.comparar(libro, periodo, datos.presentado, actual, datos.periodo_anotacion)}


def _txt():
    return Field(default_factory=list, max_length=24)


class Analisis(BaseModel):
    """D-262: TXT del PLE de uno o varios meses (hasta 24 por libro) y, si se quiere el cruce de abonos, el extracto bancario."""
    model_config = ConfigDict(extra='forbid')
    diario: list[str] = _txt()
    mayor: list[str] = _txt()
    compras: list[str] = _txt()
    ventas: list[str] = _txt()
    extracto: str | None = Field(default=None, max_length=5_000_000)
    moneda: Literal['PEN', 'USD'] = 'PEN'
    tipo_cambio: Decimal | None = Field(default=None, gt=0, le=20, decimal_places=3)
    umbral_ruc10: Decimal = Field(default=Decimal(100000), ge=0, max_digits=14, decimal_places=2)
    concentracion: Decimal = Field(default=Decimal(20), gt=0, le=100, decimal_places=2)


@router.post('/analisis')
def analisis(datos: Analisis, token: str = Depends(token_actual)) -> dict:
    """Análisis de riesgo de los libros del PLE (D-262): cuadre Diario–Mayor, bancarización, proveedores, notas de crédito de exportación,
    ventas contra la cuenta 70 y abonos del banco, con semáforo y exposición estimada. Solo lee lo recibido."""
    if any(len(t) > 10_000_000 for t in datos.diario + datos.mayor + datos.compras + datos.ventas):
        raise ErrorNegocio(422, 'DATOS', 'cada archivo del PLE puede tener hasta 10 millones de caracteres')
    if not (datos.diario or datos.mayor or datos.compras or datos.ventas or datos.extracto):
        raise ErrorNegocio(422, 'DATOS', 'suba al menos un libro del PLE o el extracto bancario')
    if datos.moneda == 'USD' and datos.tipo_cambio is None:
        raise ErrorNegocio(422, 'DATOS', 'indique el tipo de cambio del extracto en dólares')
    with transaccion(token) as conn:
        if not eventos.habilitado(conn, 'contabilidad', date.today().isoformat()):
            raise ErrorNegocio(403, 'MODULO', 'la empresa no tiene contratado el módulo Contabilidad')
    return ple_riesgos.analizar({'diario': datos.diario, 'mayor': datos.mayor, 'compras': datos.compras, 'ventas': datos.ventas}, datos.extracto,
                                datos.moneda, datos.tipo_cambio or Decimal(1), datos.umbral_ruc10, datos.concentracion)
