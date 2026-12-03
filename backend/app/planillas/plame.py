"""Planillas P.4c (D-174): archivos de importación de la PLAME (formulario 0601) según el Anexo 3 de la Planilla Electrónica
(R.M. 121-2011-TR y modificatorias; estructuras de jul. 2023) y las Tablas Paramétricas del Anexo 2 al 30/11/2026.

Se generan de la planilla mensual cerrada y, en julio, diciembre, mayo y noviembre, de la gratificación o la CTS pagadas en el mes:
- .rem (estructura 18): ingresos, descuentos y tributos del trabajador con su código de la Tabla 22, devengado y pagado. No van los
  conceptos que el PDT calcula (ONP 0607 y EsSalud 0804, entre otros).
- .jor (estructura 14): horas y minutos ordinarios y en sobretiempo.
- .snl (estructura 15): días no laborados por tipo de suspensión (Tabla 21: 07 falta no justificada, 23 descanso vacacional).
Nombre: 0601AAAAMMRUC.ext; campos separados por «|», una línea por registro. Funciones puras salvo el endpoint."""
from decimal import ROUND_HALF_UP, Decimal
from typing import Literal

from fastapi import APIRouter, Depends, Path
from fastapi.responses import Response

from app.comun.errores import ErrorNegocio
from app.comun.sesion import token_actual
from app.db import transaccion
from app.planillas import repositorio as repo
from app.planillas.router import _limites, _modulo

router = APIRouter(prefix='/api/planillas/plame', tags=['planillas'])
C = Decimal('0.01')
TIPO_DOCUMENTO = {'1': '01', '4': '04', '7': '07'}           # catálogo 06 de SUNAT → Tabla 3 de la Planilla Electrónica
FALTA, VACACIONES = '07', '23'                                # Tabla 21


def _m(v) -> str:
    return format(Decimal(v).quantize(C, ROUND_HALF_UP), 'f')


def documento(x: dict) -> tuple[str, str]:
    td = TIPO_DOCUMENTO.get(x['tipo_documento'])
    if td is None:
        raise ValueError(f"{x['nombre']}: su tipo de documento no se declara en la PLAME")
    return td, x['numero_documento']


def conceptos(x: dict, k: dict, nov: dict, rmv: Decimal) -> list[tuple[str, Decimal, Decimal]]:
    """Conceptos de la Tabla 22 de una línea de la planilla mensual: (código, devengado, pagado)."""
    salida = []
    ing = lambda c, v: salida.append((c, v, v)) if v > 0 else None
    des = lambda c, v: salida.append((c, v, v)) if v > 0 else None       # descuentos y tributos: el PDT toma el descontado
    if x['destajo'] > 0:
        ing('0103', x['destajo'])                             # destajo
    else:
        ing('0121', x['basica'] - x['vacaciones_gozadas'])    # remuneración básica
        ing('0118', x['vacaciones_gozadas'])                  # remuneración vacacional
    ing('0201', x['asignacion'])
    if x['horas_extra'] > 0:                                  # 25 % y 35 % en proporción a sus horas con recargo
        h25, h35 = nov['horas_25'] * Decimal('1.25'), nov['horas_35'] * Decimal('1.35')
        p25 = (x['horas_extra'] * h25 / (h25 + h35)).quantize(C, ROUND_HALF_UP) if h25 + h35 else x['horas_extra']
        ing('0105', p25)
        ing('0106', x['horas_extra'] - p25)
    ing('0306', x['otros_ingresos'])                          # otros ingresos remunerativos: bonificaciones regulares
    ing('0401', x['grati_pagada'])                            # agrario prorrateado
    ing('0904', x['cts_pagada'])
    ing('0314', x['beta'])
    if x['faltas'] > 0:                                       # tardanza (0704) e inasistencias (0705)
        tardanza = Decimal('0.00')
        if x['destajo'] == 0 and nov['tardanza']:
            asig = rmv * Decimal('0.10') if k['asignacion_familiar'] else Decimal('0')
            tardanza = min(x['faltas'], (Decimal(nov['tardanza']) * (k['remuneracion'] + asig) / 240 / 60).quantize(C, ROUND_HALF_UP))
        des('0704', tardanza)
        des('0705', x['faltas'] - tardanza)
    des('0701', x['adelantos'])
    des('0706', x['defectos'])                                # destajo: descuento por prendas con defecto
    des('0605', x['renta5'])
    des('0608', x['afp_aporte'])
    des('0606', x['afp_prima'])
    des('0601', x['afp_comision'])
    des('0811', x['sis'])
    return salida


def beneficio(tipo: str, b: dict) -> list[tuple[str, Decimal, Decimal]]:
    """Gratificación (0401) con su bonificación extraordinaria (0312), o CTS (0904), pagadas en el mes."""
    v = [('0401' if tipo == 'gratificacion' else '0904', b['importe'], b['importe'])]
    if b['bonificacion'] > 0:
        v.append(('0312', b['bonificacion'], b['bonificacion']))
    return [c for c in v if c[1] > 0]


def jornada(x: dict, k: dict, nov: dict) -> tuple[int, int, int, int]:
    """Horas y minutos ordinarios (días efectivos × horas de la semana ÷ 6, menos la tardanza) y en sobretiempo."""
    efectivos = max(Decimal('0'), x['dias'] - nov['faltas'] - Decimal(nov['vacaciones']))
    ordinarios = int((efectivos * Decimal(k['horas_semana']) / 6 * 60).quantize(Decimal('1'), ROUND_HALF_UP)) - int(nov['tardanza'])
    ordinarios = min(max(ordinarios, 0), 360 * 60)
    extra = min(int(((nov['horas_25'] + nov['horas_35']) * 60).quantize(Decimal('1'), ROUND_HALF_UP)), 360 * 60)
    return ordinarios // 60, ordinarios % 60, extra // 60, extra % 60


def suspensiones(nov: dict) -> list[tuple[str, int]]:
    v = [(FALTA, int(Decimal(nov['faltas']).quantize(Decimal('1'), ROUND_HALF_UP))), (VACACIONES, int(nov['vacaciones']))]
    return [(t, min(d, 31)) for t, d in v if d > 0]


def texto(filas: list[list[str]]) -> str:
    return ''.join('|'.join(f) + '|\r\n' for f in filas)


CERO = {'faltas': Decimal('0'), 'tardanza': 0, 'horas_25': Decimal('0'), 'horas_35': Decimal('0'), 'otros_ingresos': Decimal('0'), 'adelantos': Decimal('0'),
        'vacaciones': 0}


@router.get('/{periodo}/{archivo}')
def archivo_plame(periodo: str = Path(pattern=r'^[0-9]{4}-(0[1-9]|1[0-2])$'), archivo: Literal['rem', 'jor', 'snl'] = Path(),
                  token: str = Depends(token_actual)):
    """Archivo de importación de la PLAME del mes (0601AAAAMMRUC.ext), de la planilla cerrada."""
    with transaccion(token) as conn:
        _modulo(conn)
        planilla = repo.planilla_del_periodo(conn, periodo)
        if planilla is None:
            raise ErrorNegocio(409, 'PENDIENTE', f'la planilla de {periodo} no está cerrada: la PLAME se arma de la planilla cerrada')
        _, hasta = _limites(periodo)
        rmv = repo.parametro_vigente(conn, hasta)['rmv']
        nov = repo.novedades(conn, periodo)
        filas = []
        try:
            for x in repo.lineas(conn, planilla):
                k = repo.contrato(conn, x['contrato_id'])
                td, numero = documento(k)
                n = nov.get(x['contrato_id'], CERO)
                if archivo == 'rem':
                    filas += [[td, numero, c, _m(d), _m(p)] for c, d, p in conceptos(x, k, n, rmv)]
                elif archivo == 'jor':
                    filas.append([td, numero, *[str(v) for v in jornada(x, k, n)]])
                else:
                    filas += [[td, numero, t, str(d)] for t, d in suspensiones(n)]
            if archivo == 'rem':
                for tipo in ('gratificacion', 'cts'):
                    for b in repo.beneficio_lineas(conn, tipo, periodo):
                        td, numero = documento(b)
                        filas += [[td, numero, c, _m(d), _m(p)] for c, d, p in beneficio(tipo, b)]
        except ValueError as ex:
            raise ErrorNegocio(422, 'DATOS', str(ex)) from ex
        nombre = f"0601{periodo[:4]}{periodo[5:]}{repo.empresa(conn)['ruc']}.{archivo}"
    return Response(texto(filas).encode('latin-1'), media_type='text/plain; charset=iso-8859-1',
                    headers={'Content-Disposition': f'attachment; filename="{nombre}"'})
