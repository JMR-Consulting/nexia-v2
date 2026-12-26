"""PLE 7.1 Registro de Activos Fijos y 3.9 del Libro de Inventarios y Balances (intangibles, D-254). PLE 7.1 - detalle de los activos revaluados y no revaluados (D-247), anual, según el Anexo 2 de la
R.S. 286-2009/SUNAT. Nombre: LE + RUC + AAAA + 0000 + 070100 + 00 + O + I + M + 1. Sin revaluaciones ni ajuste por inflación (ceros).
Depreciación contable de NEX.IA (la tributaria y su diferencia están en el cuadro de depreciación). El CUO es el identificador del bien:
el asiento de su compra es de Contabilidad y este módulo no lo lee (D-013). El 3.9 sale de aquí por la misma razón: cada bien de una
clase con cuenta 34, con el identificador del bien como codificación interna del intangible (campo 2), su costo y su amortización
contable acumulada a la fecha del balance; nombre LE + RUC + AAAAMMDD + 030900 + oportunidad + O + I + M + 1."""
import calendar
from datetime import date
from decimal import Decimal
from typing import Literal

from fastapi import APIRouter, Depends, Path, Query
from fastapi.responses import Response

from app.activo_fijo import repositorio as repo
from app.comun.errores import ErrorNegocio
from app.comun.sesion import token_actual
from app.contabilidad import ple_validacion as validacion_ple
from app.contabilidad.ple import alfanumerico, contenido, fecha, importe, texto
from app.db import transaccion
from app.plataforma import eventos

router = APIRouter(prefix='/api/activo-fijo/ple', tags=['activo_fijo'])
METODO = {'linea_recta': '1', 'unidades': '2'}            # tabla 20: 1 línea recta, 2 unidades producidas, 9 otros
ANIO = Path(pattern=r'^20[0-9]{2}$')
FECHA_RE = r'^20[0-9]{2}-(0[1-9]|1[0-2])-(0[1-9]|[12][0-9]|3[01])$'
OPORTUNIDAD = Literal['01', '02', '03', '04', '05', '06', '07']


def registro(x: dict, anio: str, n: int) -> list[str]:
    """Un bien como registro 7.1 (campos 1 a 37)."""
    y = int(anio)
    costo_cierre = x['costo'] - x['mejoras_despues']                         # mejoras posteriores al ejercicio ya están en el costo
    base = costo_cierre - x['mejoras_anio']
    antes = x['adquisicion'].year < y
    retirado = x['retiro'] is not None and x['retiro'].year == y
    previa = x['acumulada_inicial'] + x['depreciacion_previa']
    metodo = METODO.get(x['metodo'] or '', '9')
    tasa = (Decimal(1200) / x['vida_util_meses']).quantize(Decimal('0.01')) if metodo == '1' and x['vida_util_meses'] else Decimal('0.00')
    return [f'{anio}0000', x['id'], f'M{n}', '9', alfanumerico(x['codigo'], 24), '', '', '1', x['cuenta_activo'], '9', texto(x['descripcion'], 40) or '-',
            texto(x['marca'], 20) or '-', texto(x['modelo'], 20) or '-', texto(x['serie'], 30) or '-',
            importe(base if antes else 0), importe(0 if antes else base), importe(x['mejoras_anio']), importe(-costo_cierre if retirado else 0),
            importe(0), importe(0), importe(0), importe(0), importe(0), fecha(x['adquisicion']), fecha(x['inicio']), metodo, '-', format(tasa, 'f'),
            importe(previa), importe(x['depreciacion_anio']), importe(-(previa + x['depreciacion_anio']) if retirado else 0),
            importe(0), importe(0), importe(0), importe(0), importe(0), '1']


def _libro(conn, anio: str) -> tuple[list[list[str]], str]:
    if not eventos.habilitado(conn, 'activo_fijo', f'{anio}-12-31'):
        raise ErrorNegocio(403, 'MODULO', 'la empresa no tiene contratado el módulo Activo fijo')
    return [registro(x, anio, n) for n, x in enumerate(repo.registro_ple(conn, anio), 1)], repo.empresa_ruc(conn)


def nombre(ruc: str, anio: str, con_datos: bool) -> str:
    return f"LE{ruc}{anio}0000070100001{'1' if con_datos else '0'}11.TXT"


@router.get('/{anio}/validacion')
def validacion(anio: str = ANIO, token: str = Depends(token_actual)) -> dict:
    """Revisa el registro 7.1 del ejercicio con las reglas del Anexo 2 antes de llevarlo al PLE (D-247)."""
    with transaccion(token) as conn:
        filas, ruc = _libro(conn, anio)
    archivo = nombre(ruc, anio, bool(filas))
    return {'libro': '070100', 'nombre_libro': 'Registro de Activos Fijos', 'periodo': anio, 'archivo': archivo, 'registros': len(filas),
            'observaciones': [{'registro': 0, 'campo': 0, 'mensaje': m} for m in validacion_ple.validar_nombre(archivo, ruc, anio, '070100', bool(filas))]
            + [{'registro': n, 'campo': c, 'mensaje': m} for n, c, m in validacion_ple.validar_activos(contenido(filas), anio)]}


@router.get('/{anio}')
def libro_electronico(anio: str = ANIO, token: str = Depends(token_actual)):
    """Archivo de texto del Registro de Activos Fijos 7.1 del ejercicio."""
    with transaccion(token) as conn:
        filas, ruc = _libro(conn, anio)
    return Response(contenido(filas).encode('latin-1', errors='replace'), media_type='text/plain; charset=iso-8859-1',
                    headers={'Content-Disposition': f'attachment; filename="{nombre(ruc, anio, bool(filas))}"'})


# ---- D-254: 3.9 del Libro de Inventarios y Balances ----
def intangible(x: dict, f: str, n: int) -> list[str]:
    return [f.replace('-', ''), x['id'], f'M{n}', fecha(x['adquisicion']), x['cuenta_activo'], texto(x['descripcion'], 40) or '-', importe(x['costo']),
            importe(x['amortizacion']), '1']


def _fecha_balance(f: str) -> str:
    a, m, d = map(int, f.split('-'))
    if d > calendar.monthrange(a, m)[1]:
        raise ErrorNegocio(422, 'DATOS', 'la fecha del balance no existe')
    return date(a, m, d).isoformat()


def _intangibles(conn, f: str) -> tuple[list[list[str]], str]:
    if not eventos.habilitado(conn, 'activo_fijo', f):
        raise ErrorNegocio(403, 'MODULO', 'la empresa no tiene contratado el módulo Activo fijo')
    return [intangible(x, f, n) for n, x in enumerate(repo.intangibles_al(conn, f), 1)], repo.empresa_ruc(conn)


def nombre_39(ruc: str, f: str, oportunidad: str, con_datos: bool) -> str:
    return f"LE{ruc}{f.replace('-', '')}030900{oportunidad}1{'1' if con_datos else '0'}11.TXT"


def _oportunidad(f: str, o: str | None) -> str:
    return o or ('01' if f[5:] == '12-31' else '07')


@router.get('/inventarios-balances/{fecha}/030900/validacion')
def validacion_intangibles(fecha: str = Path(pattern=FECHA_RE), oportunidad: OPORTUNIDAD | None = Query(default=None),
                           token: str = Depends(token_actual)) -> dict:
    """Revisa el 3.9 (detalle de la cuenta 34 - intangibles) a la fecha del balance con las reglas del Anexo 2."""
    f = _fecha_balance(fecha)
    o = _oportunidad(f, oportunidad)
    with transaccion(token) as conn:
        filas, ruc = _intangibles(conn, f)
    archivo = nombre_39(ruc, f, o, bool(filas))
    return {'libro': '030900', 'nombre_libro': 'Detalle del saldo de la cuenta 34 (intangibles)', 'fecha': f, 'oportunidad': o, 'archivo': archivo,
            'registros': len(filas),
            'observaciones': [{'registro': 0, 'campo': 0, 'mensaje': m} for m in validacion_ple.validar_nombre_libro3(archivo, ruc, f, '030900', o, bool(filas))]
            + [{'registro': n, 'campo': c, 'mensaje': m} for n, c, m in validacion_ple.validar_libro3(contenido(filas), '030900', f)]}


@router.get('/inventarios-balances/{fecha}/030900')
def libro_intangibles(fecha: str = Path(pattern=FECHA_RE), oportunidad: OPORTUNIDAD | None = Query(default=None), token: str = Depends(token_actual)):
    """Archivo de texto del 3.9 a la fecha del balance."""
    f = _fecha_balance(fecha)
    with transaccion(token) as conn:
        filas, ruc = _intangibles(conn, f)
    return Response(contenido(filas).encode('latin-1', errors='replace'), media_type='text/plain; charset=iso-8859-1',
                    headers={'Content-Disposition': f'attachment; filename="{nombre_39(ruc, f, _oportunidad(f, oportunidad), bool(filas))}"'})
