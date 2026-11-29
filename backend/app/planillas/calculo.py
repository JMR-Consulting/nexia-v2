"""Cálculo de la planilla mensual (contrato de Planillas v0.1 §2, D-128). Funciones puras, sin base de datos."""
from calendar import monthrange
from datetime import date
from decimal import ROUND_HALF_UP, Decimal

C = Decimal('0.01')
TRAMOS_5TA = ((5, Decimal('0.08')), (20, Decimal('0.14')), (35, Decimal('0.17')), (45, Decimal('0.20')), (None, Decimal('0.30')))


def r2(v) -> Decimal:
    return Decimal(v).quantize(C, ROUND_HALF_UP)


def dias(periodo: str, ingreso: date, cese: date | None) -> Decimal:
    """Días del mes en base 30: del ingreso (o el 1) al cese (o el 30); el 31 cuenta como 30; febrero completo son 30."""
    a, m = int(periodo[:4]), int(periodo[5:])
    ultimo = monthrange(a, m)[1]
    ini, fin = date(a, m, 1), date(a, m, ultimo)
    if ingreso > fin or (cese and cese < ini):
        return Decimal('0')
    d0 = ingreso.day if ingreso > ini else 1
    d1 = (30 if cese.day >= ultimo else min(cese.day, 30)) if cese and cese < fin else 30
    return Decimal(max(0, d1 - min(d0, 30) + 1)).quantize(C)


def impuesto_anual(renta_neta: Decimal, uit: Decimal) -> Decimal:
    impuesto, piso = Decimal('0'), Decimal('0')
    for tope, tasa in TRAMOS_5TA:
        techo = uit * tope if tope else None
        if renta_neta <= piso:
            break
        tramo = (min(renta_neta, techo) if techo else renta_neta) - piso
        impuesto += tramo * tasa
        piso = techo or piso
    return impuesto


def retencion_5ta(mes: int, proyectada: Decimal, uit: Decimal, retenido_antes: Decimal) -> Decimal:
    """Retención del mes (Reglamento de la LIR, art. 40): ene-mar ÷12; abr ÷9; may-jul ÷8; ago ÷5; set-nov ÷4; dic, el saldo."""
    imp = impuesto_anual(max(Decimal('0'), proyectada - 7 * uit), uit)
    if mes <= 3:
        v = imp / 12
    else:
        v = (imp - retenido_antes) / {4: 9, 5: 8, 6: 8, 7: 8, 8: 5, 9: 4, 10: 4, 11: 4, 12: 1}[mes]
    return max(Decimal('0.00'), r2(v))


def linea(periodo: str, k: dict, nov: dict, p: dict, afp: dict | None, anual: dict) -> dict:
    """Una línea de planilla. k: contrato; nov: novedades del mes; p: parámetros vigentes; afp: tasas de su AFP en el mes;
    anual: {'afecta': ingresos afectos del año antes de este mes, 'renta5': retenido antes}."""
    d = dias(periodo, k['ingreso'], k['cese'])
    destajo = k.get('pago', 'mensual') != 'mensual'                       # D-130: la remuneración del mes es su destajo
    base = k['destajo'] if destajo else k['remuneracion']
    asig_mes = p['rmv'] * Decimal('0.10') if k['asignacion_familiar'] else Decimal('0')
    basica, asignacion = (r2(base) if destajo else r2(base * d / 30)), r2(asig_mes * d / 30)
    hora = (base + asig_mes) / 240
    horas_extra = r2(nov['horas_25'] * hora * Decimal('1.25') + nov['horas_35'] * hora * Decimal('1.35'))
    # al destajo no se le descuentan faltas: se le paga lo producido
    faltas = Decimal('0.00') if destajo else r2(nov['faltas'] * (base + asig_mes) / 30 + Decimal(nov['tardanza']) * hora / 60)
    afecta = max(Decimal('0.00'), basica + asignacion + horas_extra + nov['otros_ingresos'] - faltas)
    onp = r2(afecta * p['onp']) if k['pension'] == 'ONP' else Decimal('0.00')
    aporte = prima = comision = Decimal('0.00')
    if k['pension'] == 'AFP':
        aporte = r2(afecta * p['afp_aporte'])
        prima = r2(min(afecta, afp['tope_prima']) * afp['prima'])
        comision = r2(afecta * afp['comision_flujo']) if k['comision'] == 'flujo' else Decimal('0.00')
    computable = base + (asignacion if destajo else asig_mes)           # destajo: lo percibido en el mes
    prorrata = (Decimal('1') if d else Decimal('0')) if destajo else d / 30     # el destajo del mes ya es lo de sus días
    grati_mes = {'general': computable / 6, 'pequena': computable / 12, 'micro': Decimal('0')}[k['regimen']] * prorrata
    mes = int(periodo[5:])
    # 5.ª: lo del año más este mes, lo que falta del año a la remuneración computable y las dos gratificaciones con su bonificación
    proyectada = anual['afecta'] + afecta + computable * (12 - mes) + {'general': 2 * computable, 'pequena': computable, 'micro': Decimal('0')}[k['regimen']] * (1 + p['essalud'])
    renta5 = retencion_5ta(mes, proyectada, p['uit'], anual['renta5'])
    neto = afecta - onp - aporte - prima - comision - renta5 - nov['adelantos']
    # destajo: lo pagado en las planillas de destajo es a cuenta (sus descuentos por defectos son recupero, 759901); lo que falte
    # retener pasa como descuento a la siguiente planilla de destajo (D-130)
    defectos = r2(k.get('defectos', 0)) if destajo else Decimal('0.00')
    a_cuenta = r2(base) - defectos if destajo else Decimal('0.00')
    neto -= defectos + a_cuenta
    por_retener = max(Decimal('0.00'), r2(-neto))
    neto = max(neto, Decimal('0.00')) if destajo else neto
    gratificacion = r2(grati_mes)
    sis = k.get('salud') == 'sis' and d > 0                              # microempresa en el SIS semicontributivo (D-129)
    return {'dias': d, 'basica': basica, 'asignacion': asignacion, 'horas_extra': horas_extra, 'otros_ingresos': r2(nov['otros_ingresos']), 'faltas': faltas,
            'afecta': afecta, 'onp': onp, 'afp_aporte': aporte, 'afp_prima': prima, 'afp_comision': comision, 'renta5': renta5, 'adelantos': r2(nov['adelantos']),
            'destajo': r2(base) if destajo else Decimal('0.00'), 'defectos': defectos, 'a_cuenta': a_cuenta,
            'por_retener': por_retener if destajo else Decimal('0.00'),
            'neto': r2(neto), 'essalud': r2(max(afecta, p['rmv'] * d / 30) * p['essalud']) if d and not sis else Decimal('0.00'),
            'sis': r2(p['sis']) if sis else Decimal('0.00'),
            'gratificacion': gratificacion, 'bonificacion': r2(gratificacion * p['essalud']),
            # CTS: remuneración computable más 1/6 de la gratificación; la pequeña empresa, media remuneración (P-71)
            'cts': r2({'general': (computable + computable / 6) / 12, 'pequena': (computable + computable / 2 / 6) / 24, 'micro': Decimal('0')}[k['regimen']] * prorrata),
            'vacaciones': r2((computable / 12 if k['regimen'] == 'general' else computable / 24) * prorrata)}
