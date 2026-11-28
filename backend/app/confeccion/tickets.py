"""Ticket del paquete con cupones desprendibles (D-116, C-10). Hoja A4 normal: el taller no necesita impresora térmica.
Cada cupón lleva el tramo, la cantidad, el código de barras Code 128 y el mismo código en números para teclearlo."""
import io

from reportlab.graphics.barcode.code128 import Code128
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfgen.canvas import Canvas

from app.confeccion.calculo import codigo_cupon

MARGEN, ALTO_CAB, ALTO_CUPON = 12 * mm, 9 * mm, 13 * mm


def legible(c: str) -> str:
    return f'{c[:4]}-{c[4:7]}-{c[7:9]}-{c[9]}'


def pdf(orden: dict, numero_orden: int, paquetes: list[dict], tramos: list[dict]) -> bytes:
    buf = io.BytesIO()
    lienzo = Canvas(buf, pagesize=A4)
    lienzo.setTitle(f"Tickets {orden['registro']}")
    ancho, alto = A4
    y = alto - MARGEN
    alto_ticket = ALTO_CAB + ALTO_CUPON * len(tramos) + 4 * mm
    for p in paquetes:
        if y - alto_ticket < MARGEN:
            lienzo.showPage()
            y = alto - MARGEN
        x0, x1 = MARGEN, ancho - MARGEN
        lienzo.setLineWidth(0.8)
        lienzo.rect(x0, y - alto_ticket + 4 * mm, x1 - x0, alto_ticket - 4 * mm)
        lienzo.setFont('Helvetica-Bold', 10)
        lienzo.drawString(x0 + 3 * mm, y - 6 * mm, f"{orden['registro']} · {orden['modelo']} · {p['color']} · TALLA {p['talla']} · PAQUETE {p['numero']} · {p['cantidad']} prendas")
        lienzo.setFont('Helvetica', 8)
        lienzo.drawRightString(x1 - 3 * mm, y - 6 * mm, orden['cliente'][:40])
        yc = y - ALTO_CAB
        for t in tramos:
            lienzo.setDash(2, 2)
            lienzo.line(x0, yc, x1, yc)
            lienzo.setDash()
            codigo = codigo_cupon(numero_orden, p['numero'], t['numero'])
            lienzo.setFont('Helvetica-Bold', 9)
            lienzo.drawString(x0 + 3 * mm, yc - 6 * mm, f"{t['numero']:02d}  {t['nombre'][:38]}")
            lienzo.setFont('Helvetica', 9)
            lienzo.drawString(x0 + 88 * mm, yc - 6 * mm, f"{p['cantidad']} pzs")
            barra = Code128(codigo, barHeight=8 * mm, barWidth=0.33 * mm)
            barra.drawOn(lienzo, x0 + 104 * mm, yc - 10.5 * mm)
            lienzo.setFont('Courier-Bold', 10)
            lienzo.drawRightString(x1 - 3 * mm, yc - 6 * mm, legible(codigo))
            yc -= ALTO_CUPON
        y -= alto_ticket + 2 * mm
    lienzo.save()
    return buf.getvalue()


def _soles(v) -> str:
    return f'S/ {v:,.2f}' if v >= 0 else f'- S/ {-v:,.2f}'


def boletas(empresa: dict, p: dict) -> bytes:
    """Boleta de pago del destajo por costurero (D-120): tres por hoja A4, con línea de firma de conformidad."""
    buf = io.BytesIO()
    lienzo = Canvas(buf, pagesize=A4)
    lienzo.setTitle(f"Boletas {p['registro']}")
    ancho, alto = A4
    alto_b = (alto - 2 * MARGEN) / 3
    for n, x in enumerate(p['lineas']):
        if n and n % 3 == 0:
            lienzo.showPage()
        y = alto - MARGEN - (n % 3) * alto_b
        x0, x1 = MARGEN, ancho - MARGEN
        lienzo.setLineWidth(0.8)
        lienzo.rect(x0, y - alto_b + 4 * mm, x1 - x0, alto_b - 6 * mm)
        lienzo.setFont('Helvetica-Bold', 11)
        lienzo.drawString(x0 + 4 * mm, y - 8 * mm, f"{empresa['razon_social']} · RUC {empresa['ruc']}")
        lienzo.setFont('Helvetica', 9)
        lienzo.drawRightString(x1 - 4 * mm, y - 8 * mm, f"Boleta de destajo · {p['registro']} · del {p['desde']} al {p['hasta']}")
        lienzo.setFont('Helvetica-Bold', 10)
        lienzo.drawString(x0 + 4 * mm, y - 15 * mm, f"Ficha {x['ficha']} · {x['nombre']}" + (f" · DNI {x['dni']}" if x['dni'] else ''))
        lienzo.setFont('Helvetica', 9)
        lienzo.drawString(x0 + 4 * mm, y - 21 * mm, f"Horas {x['horas']} · cupones {x['cupones']} · prendas {x['prendas']} · minutos {x['minutos']}"
                          + (f" · eficiencia {x['eficiencia']} %" if x['eficiencia'] is not None else ''))
        filas = [('Destajo por cupones', x['destajo']), ('Parte del módulo', x['parte_modulo']), ('Descuento por defectos', -x['descuento_defectos']),
                 ('Otros descuentos', -x['descuentos']), ('Adelantos', -x['adelantos'])]
        yy = y - 30 * mm
        for rotulo, v in filas:
            lienzo.drawString(x0 + 8 * mm, yy, rotulo)
            lienzo.drawRightString(x0 + 110 * mm, yy, _soles(v))
            yy -= 5.5 * mm
        lienzo.setFont('Helvetica-Bold', 11)
        lienzo.drawString(x0 + 8 * mm, yy - 1 * mm, 'Neto a pagar')
        lienzo.drawRightString(x0 + 110 * mm, yy - 1 * mm, _soles(max(x['neto'], 0)))
        if x['neto'] < 0:
            lienzo.setFont('Helvetica', 8)
            lienzo.drawString(x0 + 8 * mm, yy - 6 * mm, f"Saldo en contra de {_soles(-x['neto'])}: se descuenta en la planilla siguiente")
        lienzo.setFont('Helvetica', 9)
        lienzo.line(x1 - 70 * mm, y - alto_b + 18 * mm, x1 - 8 * mm, y - alto_b + 18 * mm)
        lienzo.drawCentredString(x1 - 39 * mm, y - alto_b + 13 * mm, 'Recibí conforme')
    lienzo.save()
    return buf.getvalue()
