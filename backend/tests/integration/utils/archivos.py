"""Utilidad: leer los reportes exportados (Excel y PDF) para compararlos en las pruebas."""
import io

import pdfplumber
from openpyxl import load_workbook


def celdas_xlsx(contenido: bytes) -> list[list]:
    hoja = load_workbook(io.BytesIO(contenido)).active
    return [list(f) for f in hoja.iter_rows(values_only=True)]


def texto_pdf(contenido: bytes) -> str:
    with pdfplumber.open(io.BytesIO(contenido)) as pdf:
        return '\n'.join(p.extract_text() or '' for p in pdf.pages)
