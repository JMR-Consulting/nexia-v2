"""Planilla semanal de construcción civil (D-133, D-141): cálculo por obrero, sin base de datos.
t: tabla de su categoría (jornal, BUC, movilidad); x: tasas del régimen; d: tareo (días, horas_1, horas_2, días con altura y con asfalto
caliente, feriados no laborados); p: parámetros de
Planillas (ONP, aporte AFP, EsSalud); k: contrato (pensión y comisión); afp: tasas de su AFP."""
from decimal import Decimal

from app.planillas.calculo import r2, retencion_5ta

CERO = Decimal('0.00')


def linea(t: dict, x: dict, d: dict, p: dict, k: dict, afp: dict | None, quinta: dict | None = None, cierra_mes: int | None = None,
          mes: tuple | None = None) -> dict:
    """quinta: {'mes', 'anterior', 'retenido', 'en_el_mes', 'retenido_mes'} para la renta de 5.ª del mes en que se paga la semana.
    cierra_mes: el mes (1 a 12) cuyo último día cae en la semana; en esa semana se paga la asignación por escolaridad (D-221).
    mes: (días laborados en las semanas del mes, días posibles = 6 por semana): la escolaridad mensual se paga en esa proporción (D-240)."""
    jornal, dias = t['jornal'], Decimal(d['dias'])
    basico = r2(jornal * dias)
    dominical = r2(jornal * dias / 6)                                      # descanso semanal proporcional a los días laborados
    buc = r2(basico * t['buc'])
    hora = jornal / 8
    horas_extra = r2(Decimal(d['horas_1']) * hora * (1 + x['extra_1']) + Decimal(d['horas_2']) * hora * (1 + x['extra_2']))
    movilidad = r2(t['movilidad'] * dias)                                  # condición de trabajo: no es remuneración
    # D-142 (tabla CAPECO-FTCCP 2026): altura 8 % del jornal por día con riesgo de caída libre; BAE por especialidad del operario sobre
    # el jornal de los días laborados; jornal de los feriados no laborados; asfalto caliente por día, condición de trabajo
    altura = r2(jornal * Decimal(d.get('dias_altura', 0)) * x.get('altura', CERO))
    tasa_bae = x.get(f"bae_{k['especialidad']}", CERO) if k.get('especialidad') else CERO
    bae = r2(jornal * dias * tasa_bae) if k.get('especialidad') else CERO
    # D-222 (convenio CAPECO-FTCCP): feriado laborado = jornal del descanso (va con los feriados, 0115) + sobretasa del 100 % del jornal,
    # 10 % de la BUC y 25 % de la BAE de ese día (0107); el día trabajado ya está en el básico
    fl = Decimal(d.get('feriados_laborados', 0))
    feriados = r2(jornal * (Decimal(d.get('feriados', 0)) + fl))
    feriado_laborado = r2(jornal * fl * x.get('feriado_sobretasa', CERO) + jornal * t['buc'] * fl * x.get('feriado_buc', CERO)
                          + jornal * tasa_bae * fl * x.get('feriado_bae', CERO))
    asfalto = r2(x.get('asfalto', CERO) * Decimal(d.get('dias_asfalto', 0)))
    # D-221 (Tabla 22 de la PLAME, 0309 y 0310): turno nocturno y contacto directo con agua, % del jornal básico por día, remunerativos
    nocturno = r2(jornal * Decimal(d.get('dias_nocturno', 0)) * x.get('nocturno', CERO))
    agua = r2(jornal * Decimal(d.get('dias_agua', 0)) * x.get('agua', CERO))
    # asignación por escolaridad (0211): 30 jornales básicos al año por hijo, fraccionada cada mes o completa en el mes elegido;
    # no remunerativa para aportes, afecta a la renta de 5.ª
    hijos, jornales = k.get('hijos_escolares', 0), CERO
    if hijos and cierra_mes:
        if x.get('escolaridad_pago', 'mensual') == 'mensual':
            jornales = x.get('escolaridad_jornales', CERO) / 12
            if mes and mes[1]:
                jornales = jornales * min(Decimal(1), Decimal(mes[0]) / mes[1])   # P-75 (D-240): en proporción a los días del mes
        elif cierra_mes == x.get('escolaridad_mes'):
            jornales = x.get('escolaridad_jornales', CERO)
    escolaridad = r2(jornal * jornales * hijos)
    afecta = basico + dominical + buc + horas_extra + altura + bae + feriados + feriado_laborado + nocturno + agua
    onp = r2(afecta * p['onp']) if k['pension'] == 'ONP' else CERO
    aporte = prima = comision = CERO
    if k['pension'] == 'AFP':
        aporte, prima = r2(afecta * p['afp_aporte']), r2(min(afecta, afp['tope_prima']) * afp['prima'])
        comision = r2(afecta * afp['comision_flujo']) if k['comision'] == 'flujo' else CERO
    conafovicer = r2((basico + dominical) * x['conafovicer'])
    # gratificación: 40 jornales en julio y 40 en diciembre, 80 por 360 días pagados (22.22 % del básico y el dominical, tabla CAPECO-FTCCP);
    # con la bonificación extraordinaria de la Ley 30334
    gratificacion = r2((basico + dominical) * x['gratificacion'])
    bonificacion = r2(gratificacion * (Decimal('0.0675') if k.get('salud') == 'eps' else p['essalud']))
    renta5 = CERO
    if quinta is not None:
        # renta de 5.ª del mes (art. 40 del Reglamento de la LIR): lo percibido en el año, lo del mes con esta semana, la remuneración
        # ordinaria de una semana completa por 52/12 en los meses que faltan y las dos gratificaciones de 40 jornales con su bonificación;
        # en la semana se retiene lo que falta de la retención del mes
        mensual = (jornal * 7 + jornal * t['buc'] * 6) * 52 / 12
        if hijos and x.get('escolaridad_pago', 'mensual') == 'mensual':
            mensual += jornal * x.get('escolaridad_jornales', CERO) / 12 * hijos
        proyectada = (quinta['anterior'] + quinta['en_el_mes'] + afecta + escolaridad + mensual * (12 - quinta['mes'])
                      + 80 * jornal * (1 + p['essalud']))
        renta5 = max(CERO, retencion_5ta(quinta['mes'], proyectada, p['uit'], quinta['retenido']) - quinta['retenido_mes'])
    return {'dias': dias, 'jornal': jornal, 'basico': basico, 'dominical': dominical, 'buc': buc, 'horas_extra': horas_extra, 'movilidad': movilidad,
            'afecta': afecta, 'onp': onp, 'afp': aporte + prima + comision, 'conafovicer': conafovicer,
            'altura': altura, 'bae': bae, 'feriados': feriados, 'asfalto': asfalto, 'nocturno': nocturno, 'agua': agua, 'escolaridad': escolaridad,
            'feriado_laborado': feriado_laborado,
            'renta5': renta5, 'neto': afecta + movilidad + asfalto + escolaridad - onp - aporte - prima - comision - conafovicer - renta5,
            'essalud': r2(afecta * p['essalud']), 'capacitacion': r2(basico * x['capacitacion']), 'cts': r2(basico * x['cts']),
            'vacaciones': r2(basico * x['vacaciones']), 'gratificacion': gratificacion, 'bonificacion': bonificacion}
