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


def solicitud_reposicion(empresa: dict, r: dict) -> bytes:
    """Solicitud de reposición de piezas al cliente (D-121): una hoja A4 con las piezas por paquete, color y talla."""
    buf = io.BytesIO()
    lienzo = Canvas(buf, pagesize=A4)
    lienzo.setTitle(f"Reposición {r['registro']}")
    ancho, alto = A4
    x0, x1, y = MARGEN, ancho - MARGEN, alto - MARGEN
    lienzo.setFont('Helvetica-Bold', 13)
    lienzo.drawString(x0, y - 6 * mm, empresa['razon_social'])
    lienzo.setFont('Helvetica', 9)
    lienzo.drawString(x0, y - 11 * mm, f"RUC {empresa['ruc']}")
    lienzo.setFont('Helvetica-Bold', 12)
    lienzo.drawRightString(x1, y - 6 * mm, f"Solicitud de reposición de piezas {r['registro']}")
    lienzo.setFont('Helvetica', 9)
    lienzo.drawRightString(x1, y - 11 * mm, f"Fecha {r['fecha']}")
    y -= 22 * mm
    for t in (f"Cliente: {r['cliente']} (RUC {r['ruc']})", f"Orden de servicio {r['orden']}" + (f" · pedido {r['referencia']}" if r['referencia'] else '') + f" · modelo {r['modelo']} {r['modelo_nombre']}"):
        lienzo.drawString(x0, y, t); y -= 5 * mm
    if r['observacion']:
        lienzo.drawString(x0, y, f"Observación: {r['observacion'][:110]}"); y -= 5 * mm
    y -= 4 * mm
    cols = [(x0, 'Paquete'), (x0 + 22 * mm, 'Color'), (x0 + 62 * mm, 'Talla'), (x0 + 80 * mm, 'Pieza'), (x0 + 120 * mm, 'Motivo')]
    lienzo.setFont('Helvetica-Bold', 9)
    for cx, t in cols:
        lienzo.drawString(cx, y, t)
    lienzo.drawRightString(x1 - 25 * mm, y, 'Solicitada'); lienzo.drawRightString(x1, y, 'Pendiente')
    lienzo.line(x0, y - 2 * mm, x1, y - 2 * mm)
    lienzo.setFont('Helvetica', 9)
    for ln in r['lineas']:
        y -= 6 * mm
        if y < MARGEN + 30 * mm:
            lienzo.showPage(); y = alto - MARGEN; lienzo.setFont('Helvetica', 9)
        for (cx, _), v in zip(cols, (str(ln['paquete']), ln['color'], ln['talla'], ln['pieza'], 'Fallada en la recepción' if ln['motivo'] == 'fallada' else 'Faltante')):
            lienzo.drawString(cx, y, v[:24])
        lienzo.drawRightString(x1 - 25 * mm, y, str(ln['solicitada'])); lienzo.drawRightString(x1, y, str(ln['pendiente']))
    y -= 8 * mm
    lienzo.setFont('Helvetica-Bold', 10)
    lienzo.drawRightString(x1, y, f"Total pendiente: {sum(x['pendiente'] for x in r['lineas'])} piezas")
    lienzo.setFont('Helvetica', 9)
    lienzo.line(x0, MARGEN + 15 * mm, x0 + 70 * mm, MARGEN + 15 * mm)
    lienzo.drawCentredString(x0 + 35 * mm, MARGEN + 10 * mm, 'Taller')
    lienzo.line(x1 - 70 * mm, MARGEN + 15 * mm, x1, MARGEN + 15 * mm)
    lienzo.drawCentredString(x1 - 35 * mm, MARGEN + 10 * mm, 'Recibí (cliente)')
    lienzo.save()
    return buf.getvalue()


def hoja_especificacion(empresa: dict, o: dict, e: dict) -> bytes:
    """Hoja de especificaciones de la orden (D-143): OC del cliente, cuadro de medidas por talla con su tolerancia e indicaciones,
    en A4 horizontal para colgarla en la línea de costura."""
    from reportlab.lib.pagesizes import landscape
    buf = io.BytesIO()
    hoja = landscape(A4)
    lienzo = Canvas(buf, pagesize=hoja)
    lienzo.setTitle(f"Especificaciones {o['registro']}")
    ancho, alto = hoja
    x0, x1, y = MARGEN, ancho - MARGEN, alto - MARGEN
    lienzo.setFont('Helvetica-Bold', 13)
    lienzo.drawString(x0, y - 6 * mm, empresa['razon_social'])
    lienzo.drawRightString(x1, y - 6 * mm, f"Hoja de especificaciones · {o['registro']}")
    lienzo.setFont('Helvetica', 9)
    oc = ' · '.join(x for x in (f"OC {e['oc_numero']}" if e['oc_numero'] else '', f"del {e['oc_fecha']}" if e['oc_fecha'] else '') if x) or 'OC sin registrar'
    lienzo.drawString(x0, y - 11 * mm, f"Cliente {o['cliente']} · {oc} · modelo {o['modelo']} {o['modelo_nombre']} · {o['prendas']} prendas · entrega {o['fecha_entrega']}")
    y -= 22 * mm
    tallas = o['tallas']
    if e['medidas']:
        ancho_punto, ancho_tol = 70 * mm, 24 * mm
        ancho_talla = min(28 * mm, (x1 - x0 - ancho_punto - ancho_tol) / max(len(tallas), 1))
        lienzo.setFont('Helvetica-Bold', 9)
        lienzo.drawString(x0, y, 'Punto de medida (cm)')
        for i, t in enumerate(tallas):
            lienzo.drawRightString(x0 + ancho_punto + ancho_talla * (i + 1) - 2 * mm, y, t)
        lienzo.drawRightString(x0 + ancho_punto + ancho_talla * len(tallas) + ancho_tol, y, '± Tol.')
        fin = x0 + ancho_punto + ancho_talla * len(tallas) + ancho_tol
        lienzo.line(x0, y - 2 * mm, fin, y - 2 * mm)
        lienzo.setFont('Helvetica', 10)
        for m in e['medidas']:
            y -= 7 * mm
            if y < MARGEN + 40 * mm:
                lienzo.showPage(); y = alto - MARGEN; lienzo.setFont('Helvetica', 10)
            lienzo.drawString(x0, y, m['punto'][:40])
            for i, t in enumerate(tallas):
                v = m['valores'].get(t)
                lienzo.drawRightString(x0 + ancho_punto + ancho_talla * (i + 1) - 2 * mm, y, f'{v:.1f}' if v is not None else '-')
            lienzo.drawRightString(fin, y, f"{m['tolerancia']:.1f}")
            lienzo.setStrokeGray(0.85); lienzo.line(x0, y - 2.5 * mm, fin, y - 2.5 * mm); lienzo.setStrokeGray(0)
        y -= 12 * mm
    for titulo, texto in (('Indicaciones de costura', e['costura']), ('Indicaciones de empaque', e['empaque'])):
        if not texto:
            continue
        lienzo.setFont('Helvetica-Bold', 10)
        lienzo.drawString(x0, y, titulo); y -= 5 * mm
        lienzo.setFont('Helvetica', 9)
        for parrafo in texto.splitlines():
            palabras, linea = parrafo.split(), ''
            for p in palabras + ['']:
                if p and lienzo.stringWidth(f'{linea} {p}'.strip(), 'Helvetica', 9) < x1 - x0:
                    linea = f'{linea} {p}'.strip()
                    continue
                if y < MARGEN + 10 * mm:
                    lienzo.showPage(); y = alto - MARGEN; lienzo.setFont('Helvetica', 9)
                lienzo.drawString(x0, y, linea); y -= 4.5 * mm
                linea = p
        y -= 4 * mm
    lienzo.save()
    return buf.getvalue()
