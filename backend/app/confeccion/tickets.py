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
