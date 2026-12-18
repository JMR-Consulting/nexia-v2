"""Exportación de reportes a Excel (.xlsx) y PDF (D-099). Un solo armado para los dos formatos: encabezado con la empresa,
columnas con tipo (texto o importe) y fila de totales. Los importes se escriben como números con dos decimales."""
import io
from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal

from fastapi.responses import Response

TIPOS = {'xlsx': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet', 'pdf': 'application/pdf'}


@dataclass
class Reporte:
    titulo: str
    archivo: str                                   # nombre sin extensión
    empresa: str
    ruc: str
    detalle: str                                   # p. ej. «Periodo 2026-11»
    columnas: list[tuple[str, str, str]]           # (clave, título, 'texto' | 'importe')
    filas: list[dict]
    totales: dict = field(default_factory=dict)    # clave -> valor; la primera columna lleva «Totales»
    notas: list[str] = field(default_factory=list)


def _num(v) -> float | None:
    return None if v is None or v == '' else float(Decimal(str(v)))


def _texto(v, tipo: str) -> str:
    if v is None or v == '':
        return ''
    return f'{Decimal(str(v)):,.2f}' if tipo == 'importe' else str(v)


def xlsx(r: Reporte) -> bytes:
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
    from openpyxl.utils import get_column_letter
    libro = Workbook()
    hoja = libro.active
    hoja.title = r.titulo[:31]
    hoja.append([r.titulo]); hoja['A1'].font = Font(bold=True, size=13)
    hoja.append([f'{r.empresa} · RUC {r.ruc}'])
    hoja.append([r.detalle])
    hoja.append([])
    hoja.append([t for _, t, _ in r.columnas])
    fila_titulos = hoja.max_row
    relleno = PatternFill('solid', start_color='F3EBD3')
    for i in range(1, len(r.columnas) + 1):
        celda = hoja.cell(row=fila_titulos, column=i)
        celda.font, celda.fill = Font(bold=True), relleno
        celda.border = Border(bottom=Side(style='thin'))
    for f in r.filas:
        hoja.append([_num(f.get(k)) if tipo == 'importe' else f.get(k) for k, _, tipo in r.columnas])
    if r.totales:
        hoja.append([r.totales.get(k, 'Totales' if i == 0 else None) if tipo != 'importe' else _num(r.totales.get(k))
                     for i, (k, _, tipo) in enumerate(r.columnas)])
        for i in range(1, len(r.columnas) + 1):
            c = hoja.cell(row=hoja.max_row, column=i)
            c.font, c.border = Font(bold=True), Border(top=Side(style='thin'))
    for i, (k, t, tipo) in enumerate(r.columnas, 1):
        letra = get_column_letter(i)
        largo = max([len(t)] + [len(_texto(f.get(k), tipo)) for f in r.filas[:500]])
        hoja.column_dimensions[letra].width = min(max(largo + 2, 10), 60)
        if tipo == 'importe':
            for (c,) in hoja.iter_rows(min_row=fila_titulos + 1, min_col=i, max_col=i):
                c.number_format = '#,##0.00;-#,##0.00'
                c.alignment = Alignment(horizontal='right')
    for n in r.notas:
        hoja.append([]); hoja.append([n])
    hoja.freeze_panes = hoja.cell(row=fila_titulos + 1, column=1)
    for fila in hoja.iter_rows():            # D-228: un texto que empieza con «=» (glosa, razón social) es texto, nunca una fórmula
        for c in fila:
            if c.data_type == 'f':
                c.data_type = 's'
    salida = io.BytesIO()
    libro.save(salida)
    return salida.getvalue()


def pdf(r: Reporte) -> bytes:
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4, landscape
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.lib.units import mm
    from reportlab.platypus import LongTable, Paragraph, SimpleDocTemplate, Spacer, TableStyle
    estilos = getSampleStyleSheet()
    celda = estilos['BodyText'].clone('celda', fontSize=7.5, leading=9)
    salida = io.BytesIO()
    emitido = datetime.now().strftime('%d/%m/%Y %H:%M')

    def pie(canvas, doc):
        canvas.saveState(); canvas.setFont('Helvetica', 7)
        canvas.drawString(12 * mm, 8 * mm, f'{r.empresa} · RUC {r.ruc} · {r.titulo} · emitido {emitido}')
        canvas.drawRightString(landscape(A4)[0] - 12 * mm, 8 * mm, f'Página {doc.page}')
        canvas.restoreState()

    doc = SimpleDocTemplate(salida, pagesize=landscape(A4), leftMargin=12 * mm, rightMargin=12 * mm, topMargin=12 * mm, bottomMargin=14 * mm,
                            title=r.titulo, author='NEX.IA')
    datos = [[t for _, t, _ in r.columnas]]
    for f in r.filas:
        datos.append([_texto(f.get(k), tipo) if tipo == 'importe' else Paragraph(_texto(f.get(k), tipo).replace('&', '&amp;').replace('<', '&lt;'), celda)
                      for k, _, tipo in r.columnas])
    if r.totales:
        datos.append([_texto(r.totales.get(k), tipo) if tipo == 'importe' else (r.totales.get(k) or ('Totales' if i == 0 else ''))
                      for i, (k, _, tipo) in enumerate(r.columnas)])
    ancho = landscape(A4)[0] - 24 * mm
    importes = sum(1 for _, _, t in r.columnas if t == 'importe') * 27 * mm
    pesos = [0 if t == 'importe' else (1 if k in ('fecha', 'cuenta', 'comprobante') else 3) for k, _, t in r.columnas]
    anchos = [27 * mm if t == 'importe' else (ancho - importes) * p / sum(pesos) for (_, _, t), p in zip(r.columnas, pesos)]
    tabla = LongTable(datos, colWidths=anchos, repeatRows=1)
    estilo = [('FONT', (0, 0), (-1, 0), 'Helvetica-Bold', 8), ('FONT', (0, 1), (-1, -1), 'Helvetica', 7.5),
              ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#F3EBD3')), ('LINEBELOW', (0, 0), (-1, 0), 0.6, colors.HexColor('#1F3864')),
              ('VALIGN', (0, 0), (-1, -1), 'TOP'), ('ROWBACKGROUNDS', (0, 1), (-1, -2 if r.totales else -1), [colors.white, colors.HexColor('#F7F8FB')])]
    for i, (_, _, tipo) in enumerate(r.columnas):
        if tipo == 'importe':
            estilo.append(('ALIGN', (i, 0), (i, -1), 'RIGHT'))
    if r.totales:
        estilo += [('FONT', (0, -1), (-1, -1), 'Helvetica-Bold', 8), ('LINEABOVE', (0, -1), (-1, -1), 0.6, colors.black)]
    tabla.setStyle(TableStyle(estilo))
    partes = [Paragraph(f'<b>{r.titulo}</b>', estilos['Title']), Paragraph(f'{r.empresa} · RUC {r.ruc} · {r.detalle}', estilos['Normal']),
              Spacer(1, 4 * mm), tabla]
    for n in r.notas:
        partes += [Spacer(1, 3 * mm), Paragraph(n, estilos['Italic'])]
    doc.build(partes, onFirstPage=pie, onLaterPages=pie)
    return salida.getvalue()


def respuesta(r: Reporte, formato: str) -> Response:
    contenido = xlsx(r) if formato == 'xlsx' else pdf(r)
    return Response(content=contenido, media_type=TIPOS[formato],
                    headers={'Content-Disposition': f'attachment; filename="{r.archivo}.{formato}"', 'Cache-Control': 'no-store'})
