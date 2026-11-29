"""Planilla semanal de construcción civil (D-133): cálculo por obrero, sin base de datos.
t: tabla de su categoría (jornal, BUC, movilidad); x: tasas del régimen; d: tareo (días, horas_1, horas_2); p: parámetros de
Planillas (ONP, aporte AFP, EsSalud); k: contrato (pensión y comisión); afp: tasas de su AFP."""
from decimal import Decimal

from app.planillas.calculo import r2

CERO = Decimal('0.00')


def linea(t: dict, x: dict, d: dict, p: dict, k: dict, afp: dict | None) -> dict:
    jornal, dias = t['jornal'], Decimal(d['dias'])
    basico = r2(jornal * dias)
    dominical = r2(jornal * dias / 6)                                      # descanso semanal proporcional a los días laborados
    buc = r2(basico * t['buc'])
    hora = jornal / 8
    horas_extra = r2(Decimal(d['horas_1']) * hora * (1 + x['extra_1']) + Decimal(d['horas_2']) * hora * (1 + x['extra_2']))
    movilidad = r2(t['movilidad'] * dias)                                  # condición de trabajo: no es remuneración
    afecta = basico + dominical + buc + horas_extra
    onp = r2(afecta * p['onp']) if k['pension'] == 'ONP' else CERO
    aporte = prima = comision = CERO
    if k['pension'] == 'AFP':
        aporte, prima = r2(afecta * p['afp_aporte']), r2(min(afecta, afp['tope_prima']) * afp['prima'])
        comision = r2(afecta * afp['comision_flujo']) if k['comision'] == 'flujo' else CERO
    conafovicer = r2((basico + dominical) * x['conafovicer'])
    return {'dias': dias, 'jornal': jornal, 'basico': basico, 'dominical': dominical, 'buc': buc, 'horas_extra': horas_extra, 'movilidad': movilidad,
            'afecta': afecta, 'onp': onp, 'afp': aporte + prima + comision, 'conafovicer': conafovicer,
            'neto': afecta + movilidad - onp - aporte - prima - comision - conafovicer,
            'essalud': r2(afecta * p['essalud']), 'capacitacion': r2(basico * x['capacitacion']), 'cts': r2(basico * x['cts']),
            'vacaciones': r2(basico * x['vacaciones']), 'gratificacion': r2(basico * x['gratificacion'])}
