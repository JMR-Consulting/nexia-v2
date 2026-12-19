"""Planillas P.4c (D-174): archivos de importación de la PLAME (formulario 0601) según el Anexo 3 de la Planilla Electrónica
(R.M. 121-2011-TR y modificatorias; estructuras de jul. 2023) y las Tablas Paramétricas del Anexo 2 al 30/11/2026.

Se generan de la planilla mensual cerrada y, en julio, diciembre, mayo y noviembre, de la gratificación o la CTS pagadas en el mes:
- .rem (estructura 18): ingresos, descuentos y tributos del trabajador con su código de la Tabla 22, devengado y pagado. No van los
  conceptos que el PDT calcula (ONP 0607 y EsSalud 0804, entre otros).
- .jor (estructura 14): horas y minutos ordinarios y en sobretiempo.
- .snl (estructura 15): días no laborados por tipo de suspensión (Tabla 21: 07 falta no justificada, 23 descanso vacacional, 20 incapacidad
  de los primeros 20 días, 21 incapacidad subsidiada y 22 maternidad; D-188).
Los obreros de construcción civil entran con la suma de sus planillas semanales pagadas en el mes (D-176).
Nombre: 0601AAAAMMRUC.ext; campos separados por «|», una línea por registro. Funciones puras salvo el endpoint."""
from decimal import ROUND_HALF_UP, Decimal
from typing import Literal

from fastapi import APIRouter, Depends, Path
from fastapi.responses import Response

from app.comun.errores import ErrorNegocio
from app.comun.sesion import lectura, token_actual
from app.db import transaccion
from app.planillas import repositorio as repo
from app.planillas import subsidios
from app.planillas.router import _limites, _modulo, descansos_del_mes

router = APIRouter(prefix='/api/planillas/plame', dependencies=[Depends(lectura('planillas.planilla.consultar'))], tags=['planillas'])
C = Decimal('0.01')
TIPO_DOCUMENTO = {'1': '01', '4': '04', '7': '07', 'A': '22'}         # catálogo 06 de SUNAT → Tabla 3 de la Planilla Electrónica
FALTA, VACACIONES = '07', '23'                                # Tabla 21
INCAPACIDAD, SUBSIDIO_INCAPACIDAD, MATERNIDAD = '20', '21', '22'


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
    if x.get('subsidio', 0) > 0:                              # D-188: subsidios de EsSalud, sin aportes ni retenciones
        incapacidad, maternidad = subsidios.importes(x['subsidio'], nov.get('dias_enfermedad', 0), nov.get('dias_maternidad', 0))
        ing('0916', incapacidad)
        ing('0915', maternidad)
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
    descanso = nov.get('dias_incapacidad', 0) + nov.get('dias_enfermedad', 0) + nov.get('dias_maternidad', 0)
    efectivos = max(Decimal('0'), x['dias'] - nov['faltas'] - Decimal(nov['vacaciones']) - descanso)
    ordinarios = int((efectivos * Decimal(k['horas_semana']) / 6 * 60).quantize(Decimal('1'), ROUND_HALF_UP)) - int(nov['tardanza'])
    ordinarios = min(max(ordinarios, 0), 360 * 60)
    extra = min(int(((nov['horas_25'] + nov['horas_35']) * 60).quantize(Decimal('1'), ROUND_HALF_UP)), 360 * 60)
    return ordinarios // 60, ordinarios % 60, extra // 60, extra % 60


def suspensiones(nov: dict) -> list[tuple[str, int]]:
    v = [(FALTA, int(Decimal(nov['faltas']).quantize(Decimal('1'), ROUND_HALF_UP))), (VACACIONES, int(nov['vacaciones'])),
         (INCAPACIDAD, nov.get('dias_incapacidad', 0)), (SUBSIDIO_INCAPACIDAD, nov.get('dias_enfermedad', 0)), (MATERNIDAD, nov.get('dias_maternidad', 0))]
    return [(t, min(d, 31)) for t, d in v if d > 0]


def conceptos_cc(l: dict, x: dict, p: dict, afp: dict | None) -> list[tuple[str, Decimal, Decimal]]:
    """Conceptos de la Tabla 22 de una semana de construcción civil. x: tasas del régimen; p: parámetros de Planillas; afp: tasas de su AFP.
    Horas extra: las dos primeras horas del día (0105) y las demás (0106), en proporción a sus horas con recargo."""
    salida = []
    ing = lambda c, v: salida.append((c, v, v)) if v > 0 else None
    ing('0121', l['basico'])
    ing('0115', l['dominical'] + l['feriados'])
    ing('0311', l['buc'])
    if l['horas_extra'] > 0:
        e1, e2 = l['horas_1'] * (1 + x['extra_1']), l['horas_2'] * (1 + x['extra_2'])
        p1 = (l['horas_extra'] * e1 / (e1 + e2)).quantize(C, ROUND_HALF_UP) if e1 + e2 else l['horas_extra']
        ing('0105', p1)
        ing('0106', l['horas_extra'] - p1)
    ing('0303', l['altura'])
    ing('0306', l['bae'])
    ing('0107', l.get('feriado_laborado', 0))                         # D-222: sobretasa y adicionales del feriado laborado
    ing('0309', l.get('nocturno', 0))                                 # D-221: turno nocturno 20 % del jornal básico
    ing('0310', l.get('agua', 0))                                     # D-221: contacto directo con agua
    ing('0211', l.get('escolaridad', 0))                              # D-221: asignación por escolaridad, 30 jornales al año por hijo
    ing('0909', l['movilidad'])
    ing('0917', l['asfalto'])
    ing('0602', l['conafovicer'])
    ing('0605', l['renta5'])
    if l['pension'] == 'AFP' and l['afp'] > 0:                       # la semana guarda el total de la AFP: se separa como se calculó
        aporte = (l['afecta'] * p['afp_aporte']).quantize(C, ROUND_HALF_UP)
        prima = (min(l['afecta'], afp['tope_prima']) * afp['prima']).quantize(C, ROUND_HALF_UP)
        ing('0608', aporte)
        ing('0606', prima)
        ing('0601', l['afp'] - aporte - prima)
    return salida


def sumar(conceptos_: list[tuple[str, Decimal, Decimal]]) -> list[tuple[str, Decimal, Decimal]]:
    """Suma por código, en el orden en que aparecen."""
    t: dict[str, list[Decimal]] = {}
    for c, d, p in conceptos_:
        t.setdefault(c, [Decimal('0'), Decimal('0')])
        t[c][0] += d
        t[c][1] += p
    return [(c, d, p) for c, (d, p) in t.items()]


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
        if planilla is None and not repo.lineas_cc_mes(conn, periodo):
            raise ErrorNegocio(409, 'PENDIENTE', f'la planilla de {periodo} no está cerrada: la PLAME se arma de la planilla cerrada')
        _, hasta = _limites(periodo)
        rmv = (repo.parametro_vigente(conn, hasta) or {'rmv': Decimal('0')})['rmv']
        nov, descansos = repo.novedades(conn, periodo), descansos_del_mes(conn, periodo)
        filas = []
        try:
            for x in (repo.lineas(conn, planilla) if planilla else []):
                k = repo.contrato(conn, x['contrato_id'])
                td, numero = documento(k)
                n = {**nov.get(x['contrato_id'], CERO), **descansos.get(x['contrato_id'], {})}
                if archivo == 'rem':
                    filas += [[td, numero, c, _m(d), _m(p)] for c, d, p in conceptos(x, k, n, rmv)]
                elif archivo == 'jor':
                    filas.append([td, numero, *[str(v) for v in jornada(x, k, n)]])
                else:
                    filas += [[td, numero, t, str(d)] for t, d in suspensiones(n)]
            obreros: dict[tuple[str, str], list[dict]] = {}
            for l in repo.lineas_cc_mes(conn, periodo):
                obreros.setdefault(documento(l), []).append(l)
            for (td, numero), semanas in obreros.items():
                if archivo == 'rem':
                    c = []
                    for l in semanas:
                        _, x = repo.tabla_vigente(conn, l['semana'].isoformat())
                        p = repo.parametro_vigente(conn, l['pagada'].isoformat())
                        afp = repo.afp_vigente(conn, l['afp_nombre'], l['pagada'].isoformat()[:7]) if l['pension'] == 'AFP' else None
                        c += conceptos_cc(l, x, p, afp)
                    filas += [[td, numero, k, _m(d), _m(v)] for k, d, v in sumar(c)]
                elif archivo == 'jor':
                    ordinarios = int(sum((l['dias'] for l in semanas), Decimal('0')) * 8 * 60)
                    extra = int((sum((l['horas_1'] + l['horas_2'] for l in semanas), Decimal('0')) * 60).quantize(Decimal('1'), ROUND_HALF_UP))
                    filas.append([td, numero, str(min(ordinarios, 21600) // 60), str(min(ordinarios, 21600) % 60), str(min(extra, 21600) // 60), str(min(extra, 21600) % 60)])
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
