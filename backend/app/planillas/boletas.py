"""Boleta de pago de remuneraciones (D-128): una por trabajador, dos por hoja A4, con ingresos, descuentos, neto y aportes del empleador.
Mensual de la planilla y semanal de la obra de construcción civil (D-138)."""
import io
from decimal import Decimal

from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfgen.canvas import Canvas

MESES = ('enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio', 'julio', 'agosto', 'setiembre', 'octubre', 'noviembre', 'diciembre')
REGIMEN = {'general': 'Régimen general', 'pequena': 'Pequeña empresa', 'micro': 'Microempresa', 'agrario': 'Régimen agrario', 'construccion': 'Construcción civil'}
CATEGORIA = {'operario': 'Operario', 'oficial': 'Oficial', 'peon': 'Peón'}


def _m(v) -> str:
    return f'{Decimal(v):,.2f}'


def _boleta(c: Canvas, y0: float, empresa: dict, rotulo: str, datos: list, ingresos: list, descuentos: list, aportes: list, total_ingresos, neto) -> None:
    izq, der, ancho = 15 * mm, 195 * mm, 180 * mm
    c.setFont('Helvetica-Bold', 11)
    c.drawString(izq, y0, empresa['razon_social'])
    c.setFont('Helvetica', 8.5)
    c.drawString(izq, y0 - 4.5 * mm, f"RUC {empresa['ruc']}")
    c.setFont('Helvetica-Bold', 10)
    c.drawRightString(der, y0, 'BOLETA DE PAGO DE REMUNERACIONES')
    c.setFont('Helvetica', 8.5)
    c.drawRightString(der, y0 - 4.5 * mm, rotulo)
    y = y0 - 12 * mm
    c.setFont('Helvetica', 8.5)
    for i, (k, v) in enumerate(datos):
        cx = izq + (i % 3) * 60 * mm
        cy = y - (i // 3) * 5 * mm
        c.setFillGray(0.4); c.drawString(cx, cy, k); c.setFillGray(0)
        c.drawString(cx + 26 * mm, cy, str(v)[:30])
    y -= 14 * mm
    cols = ((izq, 'INGRESOS', ingresos), (izq + 62 * mm, 'DESCUENTOS', descuentos), (izq + 124 * mm, 'APORTES DEL EMPLEADOR', aportes))
    c.setLineWidth(0.4)
    c.line(izq, y + 3.5 * mm, izq + ancho, y + 3.5 * mm)
    for cx, titulo, filas in cols:
        c.setFont('Helvetica-Bold', 8.5)
        c.drawString(cx, y, titulo)
        c.setFont('Helvetica', 8.5)
        fy = y - 5 * mm
        for k, v in filas:
            if Decimal(v) == 0:
                continue
            c.drawString(cx, fy, k)
            c.drawRightString(cx + 56 * mm, fy, _m(v))
            fy -= 4.5 * mm
    y -= 36 * mm
    c.line(izq, y + 3.5 * mm, izq + ancho, y + 3.5 * mm)
    tot_desc = sum(Decimal(v) for _, v in descuentos)
    c.setFont('Helvetica-Bold', 9)
    c.drawString(izq, y, 'Total ingresos'); c.drawRightString(izq + 56 * mm, y, _m(total_ingresos))
    c.drawString(izq + 62 * mm, y, 'Total descuentos'); c.drawRightString(izq + 118 * mm, y, _m(tot_desc))
    c.drawString(izq + 124 * mm, y, 'NETO A PAGAR'); c.drawRightString(der, y, 'S/ ' + _m(neto))
    y -= 16 * mm
    c.setFont('Helvetica', 8)
    c.line(izq + 10 * mm, y, izq + 70 * mm, y); c.drawCentredString(izq + 40 * mm, y - 4 * mm, 'Empleador')
    c.line(izq + 110 * mm, y, izq + 170 * mm, y); c.drawCentredString(izq + 140 * mm, y - 4 * mm, 'Trabajador')


def _mensual(p: dict, x: dict) -> tuple:
    a, m = p['periodo'][:4], int(p['periodo'][5:])
    datos = [('Trabajador', x['nombre']), ('Documento', x['numero_documento']), ('Cargo', x['cargo']), ('Régimen', REGIMEN[x['regimen']]),
             ('Sistema de pensiones', x['afp'] or 'ONP'), ('Días laborados', f"{x['dias']:g}")]
    destajo = Decimal(x['destajo']) > 0
    vac = Decimal(x.get('vacaciones_gozadas', 0))
    ingresos = [('Destajo del mes' if destajo else 'Remuneración básica', Decimal(x['basica']) - vac), ('Remuneración vacacional', vac), ('Asignación familiar', x['asignacion']), ('Horas extra', x['horas_extra']),
                ('Otros ingresos', x['otros_ingresos']), ('Faltas y tardanzas', -x['faltas']), ('Gratificación (Ley 31110)', x['grati_pagada']),
                ('CTS (Ley 31110)', x['cts_pagada']), ('BETA (no remunerativa)', x['beta']), ('Subsidio EsSalud (no remunerativo)', x.get('subsidio', 0))]
    descuentos = [('ONP', x['onp']), ('AFP aporte', x['afp_aporte']), ('AFP prima de seguro', x['afp_prima']), ('AFP comisión', x['afp_comision']),
                  ('Renta de 5.ª categoría', x['renta5']), ('Adelantos', x['adelantos']), ('Descuento por defectos', x['defectos']),
                  ('Pagado a cuenta (destajo)', x['a_cuenta'])]
    aportes = [('EsSalud', x['essalud']), ('SIS semicontributivo', x['sis'])]
    return (f"{MESES[m - 1].capitalize()} de {a} · {p['registro']}", datos, ingresos, descuentos, aportes,
            Decimal(x['afecta']) + Decimal(x['cts_pagada']) + Decimal(x['beta']) + Decimal(x.get('subsidio', 0)), x['neto'])


def _semanal(s: dict, x: dict) -> tuple:
    datos = [('Trabajador', x['nombre']), ('Documento', x['numero_documento']), ('Categoría', CATEGORIA[x['categoria']]), ('Obra', s['obra']),
             ('Sistema de pensiones', x['afp_nombre'] or 'ONP'), ('Días laborados', f"{x['dias']:g}")]
    ingresos = [('Jornal básico', x['basico']), ('Dominical', x['dominical']), ('BUC', x['buc']), ('Horas extra', x['horas_extra']),
                ('Bonificación por altura', x.get('altura', 0)), ('Alta especialización (BAE)', x.get('bae', 0)), ('Feriados no laborados', x.get('feriados', 0)),
                ('Feriado laborado', x.get('feriado_laborado', 0)), ('Turno nocturno', x.get('nocturno', 0)), ('Contacto directo con agua', x.get('agua', 0)),
                ('Movilidad (no remunerativa)', x['movilidad']), ('Asfalto caliente (no remun.)', x.get('asfalto', 0)),
                ('Asignación por escolaridad', x.get('escolaridad', 0))]
    descuentos = [('ONP', x['onp']), ('AFP', x['afp']), ('Conafovicer', x['conafovicer']), ('Renta de 5.ª categoría', x.get('renta5', 0))]
    aportes = [('EsSalud', x['essalud'])]
    rotulo = f"Semana del {s['semana'].strftime('%d/%m/%Y')} al {s['hasta'].strftime('%d/%m/%Y')} · {s['registro']}"
    return rotulo, datos, ingresos, descuentos, aportes, Decimal(x['afecta']) + Decimal(x['movilidad']) + Decimal(x.get('asfalto', 0)) + Decimal(x.get('escolaridad', 0)), x['neto']


def _documento(titulo: str, partes: list[tuple], empresa: dict) -> bytes:
    buf = io.BytesIO()
    c = Canvas(buf, pagesize=A4)
    c.setTitle(titulo)
    alto = A4[1]
    for i, b in enumerate(partes):
        if i and i % 2 == 0:
            c.showPage()
        _boleta(c, alto - 18 * mm - (i % 2) * (alto / 2), empresa, *b)
        if i % 2 == 0:
            c.setDash(2, 2); c.line(10 * mm, alto / 2, 200 * mm, alto / 2); c.setDash()
    c.save()
    return buf.getvalue()


def pdf(empresa: dict, planilla: dict, lineas: list[dict]) -> bytes:
    return _documento(f"Boletas de pago {planilla['periodo']}", [_mensual(planilla, x) for x in lineas], empresa)


def pdf_semanal(empresa: dict, semana: dict, lineas: list[dict]) -> bytes:
    """Boletas de la planilla semanal de construcción civil: una por obrero."""
    return _documento(f"Boletas de pago {semana['obra']} {semana['semana']}", [_semanal(semana, x) for x in lineas], empresa)
