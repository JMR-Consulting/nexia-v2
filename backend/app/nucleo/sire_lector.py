"""Lectura de la propuesta SIRE (RCE de compras y RVIE de ventas) exportada por SUNAT en TXT, sola o dentro de un ZIP.

Se lee por los títulos de la primera fila (separador «|»), sin depender del orden de las columnas, porque SUNAT ha ido
agregando columnas entre versiones de los manuales. Los títulos se comparan sin tildes, mayúsculas ni signos. Si falta
una columna necesaria, la carga se detiene y el mensaje lista los títulos encontrados (P-59: validar con un archivo real).
"""
import io
import re
import unicodedata
import zipfile
from datetime import date, datetime
from decimal import Decimal, InvalidOperation


def clave(t: str) -> str:
    t = ''.join(x for x in unicodedata.normalize('NFD', t) if unicodedata.category(x) != 'Mn')
    return re.sub(r'[^a-z0-9]', '', t.lower())


COMUNES = {
    'periodo': ['periodo'],
    'fecha_emision': ['fechadeemision', 'fechaemision'],
    'tipo_comprobante': ['tipocpdoc', 'tipocp'],
    'serie': ['seriedelcdp', 'seriecdp'],
    'numero': ['nrocpodocnroinicialrango', 'nrocpodocnroinicial', 'nrocp'],
    'tipo_documento_contraparte': ['tipodocidentidad'],
    'documento_contraparte': ['nrodocidentidad'],
    'nombre_contraparte': ['apellidosnombresrazonsocial'],
    'total': ['totalcp'],
    'moneda': ['moneda'],
    'tipo_cambio': ['tipodecambio', 'tipocambio'],
}
IMPORTES = {
    'compras': {'base_gravada': [['bigravadodg'], ['bigravadodgng'], ['bigravadodng']],
                'igv': [['igvipmdg'], ['igvipmdgng'], ['igvipmdng']],
                'no_gravado': [['valoradqng']],
                'otros': [['isc'], ['icbper'], ['otrostribcargos', 'otrostributoscargos']]},
    'ventas': {'base_gravada': [['bigravada']], 'igv': [['igvipm']],
               'exportacion': [['valorfacturadoexportacion']], 'no_gravado': [['mtoexonerado'], ['mtoinafecto']],
               'otros': [['isc'], ['icbper'], ['otrostributos']]},
}
# columnas que, si existen, se restan (descuentos del RVIE)
RESTAS = {'ventas': {'base_gravada': ['dsctobi'], 'igv': ['dsctoigvipm']}, 'compras': {}}


def texto(contenido: bytes) -> str:
    if contenido[:2] == b'PK':
        with zipfile.ZipFile(io.BytesIO(contenido)) as z:
            nombre = next((n for n in z.namelist() if n.lower().endswith(('.txt', '.csv'))), None)
            if nombre is None:
                raise ValueError('el ZIP no contiene un archivo TXT de la propuesta')
            contenido = z.read(nombre)
    for cod in ('utf-8-sig', 'latin-1'):
        try:
            return contenido.decode(cod)
        except UnicodeDecodeError:
            continue
    raise ValueError('no se pudo leer el archivo')


def _importe(v: str) -> Decimal:
    v = (v or '').strip().replace(',', '')
    if not v:
        return Decimal('0.00')
    try:
        return Decimal(v).quantize(Decimal('0.01'))
    except InvalidOperation as ex:
        raise ValueError(f'importe inválido: {v}') from ex


def _fecha(v: str) -> date:
    v = v.strip()
    for f in ('%d/%m/%Y', '%Y-%m-%d'):
        try:
            return datetime.strptime(v, f).date()
        except ValueError:
            continue
    raise ValueError(f'fecha inválida: {v}')


def leer(contenido: bytes, libro: str) -> list[dict]:
    """Comprobantes de la propuesta. libro: 'compras' (RCE) o 'ventas' (RVIE)."""
    filas = [f for f in texto(contenido).splitlines() if f.strip()]
    if not filas:
        raise ValueError('el archivo está vacío')
    titulos = [clave(t) for t in filas[0].split('|')]
    pos = {}

    def buscar(alias: list[str]) -> int | None:
        return next((titulos.index(a) for a in alias if a in titulos), None)

    faltan = []
    for campo, alias in COMUNES.items():
        i = buscar(alias)
        if i is None and campo != 'tipo_cambio':
            faltan.append(campo)
        pos[campo] = i
    sumas = {}
    for campo, grupos in IMPORTES[libro].items():
        idx = [buscar(a) for a in grupos]
        if all(i is None for i in idx):
            faltan.append(campo)
        sumas[campo] = [i for i in idx if i is not None]
    if faltan:
        raise ValueError(f'el archivo no tiene el formato de la propuesta {"RCE" if libro == "compras" else "RVIE"}; faltan: {", ".join(faltan)}. '
                         f'Títulos encontrados: {" | ".join(filas[0].split("|")[:40])}')
    restas = {c: [i for i in (buscar([a]) for a in al) if i is not None] for c, al in RESTAS[libro].items()}
    salida = []
    for n, f in enumerate(filas[1:], 2):
        c = f.split('|')
        g = lambda campo: c[pos[campo]].strip() if pos[campo] is not None and pos[campo] < len(c) else ''
        try:
            per = g('periodo')
            fila = {'periodo': f'{per[:4]}-{per[4:6]}' if re.fullmatch(r'\d{6}', per) else per,
                    'fecha_emision': _fecha(g('fecha_emision')), 'tipo_comprobante': g('tipo_comprobante').zfill(2),
                    'serie': g('serie').upper(), 'numero': g('numero').lstrip('0') or '0',
                    'tipo_documento_contraparte': g('tipo_documento_contraparte') or '0', 'documento_contraparte': g('documento_contraparte'),
                    'nombre_contraparte': g('nombre_contraparte')[:250], 'total': _importe(g('total')),
                    'moneda': (g('moneda') or 'PEN').upper(), 'tipo_cambio': _importe(g('tipo_cambio')) if g('tipo_cambio') else None}
            for campo, idx in sumas.items():
                fila[campo] = sum((_importe(c[i]) for i in idx if i < len(c)), Decimal('0.00'))
                fila[campo] -= sum((_importe(c[i]) for i in restas.get(campo, []) if i < len(c)), Decimal('0.00'))
        except ValueError as ex:
            raise ValueError(f'línea {n}: {ex}') from ex
        fila.setdefault('exportacion', Decimal('0.00'))                # el RCE no la tiene
        if fila['tipo_cambio'] in (None, Decimal('0.00')) or fila['moneda'] == 'PEN':
            fila['tipo_cambio'] = None
        salida.append(fila)
    return salida
