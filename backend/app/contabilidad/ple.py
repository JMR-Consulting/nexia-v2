"""Libros electrónicos del PLE (P-54, D-192): 5.1 Libro Diario, 5.3 Detalle del Plan Contable y 6.1 Libro Mayor, según el Anexo 2 de la
R.S. 286-2009/SUNAT (estructuras entregadas por Pablo el 07/12). Campos separados por «|», cada registro termina en «|».
Nombre: LE + RUC + AAAA + MM + 00 + libro + 00 + O (1, empresa operativa) + I (1 con información, 0 sin ella) + M (1, soles) + 1 (PLE).
El asiento de un comprobante de compra o de venta toma del índice de comprobantes de Contabilidad (D-146, sin leer las tablas de Compras y
Ventas, D-013) el tipo, la serie y el número (campos 10 a 12) y la fecha de emisión (campo 15), y lleva en el campo 20 el dato estructurado:
código del registro (140100 ventas, 080100 compras), periodo, CUO y correlativo, separados por «&» (D-198). Los demás asientos llevan el
documento interno (tabla 10: 00, otros) y el campo 20 vacío. Funciones puras salvo el endpoint."""
import re
from decimal import Decimal
from typing import Literal

from fastapi import APIRouter, Depends, Path
from fastapi.responses import Response

from app.comun.errores import ErrorNegocio
from app.comun.sesion import token_actual
from app.contabilidad import ple_validacion as validacion_ple
from app.contabilidad import repositorio as repo
from app.db import transaccion
from app.plataforma import eventos

router = APIRouter(prefix='/api/contabilidad/ple', tags=['contabilidad'])
LIBROS = {'050100': 'Libro Diario', '050300': 'Libro Diario - Detalle del Plan Contable', '060100': 'Libro Mayor'}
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


def contenido(filas: list[list[str]]) -> str:
    return ''.join('|'.join(f) + '|\r\n' for f in filas)


def nombre(ruc: str, periodo: str, libro: str, con_datos: bool) -> str:
    return f"LE{ruc}{periodo[:4]}{periodo[5:]}00{libro}001{1 if con_datos else 0}11.TXT"


def _libro(conn, periodo: str, libro: str) -> tuple[list[list[str]], str]:
    if not eventos.habilitado(conn, 'contabilidad', f'{periodo}-01'):
        raise ErrorNegocio(403, 'MODULO', 'la empresa no tiene contratado el módulo Contabilidad')
    if libro == '050300':
        filas = [plan(x, periodo) for x in repo.plan_ple(conn)]
    else:
        lineas = repo.lineas_ple(conn, periodo)
        if libro == '060100':
            lineas.sort(key=lambda x: (x['cuenta'], x['fecha'], x['asiento_id'], x['orden']))
        filas = [registro(x, periodo) for x in lineas]
    return filas, repo.empresa_actual(conn)['ruc']


@router.get('/{periodo}/{libro}/validacion')
def validacion(periodo: str = Path(pattern=r'^[0-9]{4}-(0[1-9]|1[0-2])$'), libro: Literal['050100', '050300', '060100'] = Path(),
               token: str = Depends(token_actual)) -> dict:
    """Revisa el libro con las reglas del Anexo 2 antes de llevarlo al PLE de SUNAT (D-244): lo que el programa de SUNAT rechazaría."""
    with transaccion(token) as conn:
        filas, ruc = _libro(conn, periodo, libro)
        cuentas = {x['codigo'] for x in repo.plan_ple(conn)} if libro != '050300' else set()
    texto_libro, archivo = contenido(filas), nombre(ruc, periodo, libro, bool(filas))
    obs = validacion_ple.validar_plan(texto_libro, periodo) if libro == '050300' else validacion_ple.validar_diario(texto_libro, periodo, cuentas)
    return {'libro': libro, 'nombre_libro': LIBROS[libro], 'periodo': periodo, 'archivo': archivo, 'registros': len(filas),
            'observaciones': [{'registro': 0, 'campo': 0, 'mensaje': m} for m in validacion_ple.validar_nombre(archivo, ruc, periodo, libro, bool(filas))]
            + [{'registro': n, 'campo': c, 'mensaje': m} for n, c, m in obs]}


@router.get('/{periodo}/{libro}')
def libro_electronico(periodo: str = Path(pattern=r'^[0-9]{4}-(0[1-9]|1[0-2])$'), libro: Literal['050100', '050300', '060100'] = Path(),
                      token: str = Depends(token_actual)):
    """Archivo de texto del libro electrónico del periodo para validarlo en el PLE de SUNAT."""
    with transaccion(token) as conn:
        filas, ruc = _libro(conn, periodo, libro)
    return Response(contenido(filas).encode('latin-1', errors='replace'), media_type='text/plain; charset=iso-8859-1',
                    headers={'Content-Disposition': f'attachment; filename="{nombre(ruc, periodo, libro, bool(filas))}"'})
