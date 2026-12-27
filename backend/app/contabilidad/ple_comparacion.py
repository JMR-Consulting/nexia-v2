"""Auditoría preventiva del PLE (D-261): compara el TXT de un libro presentado a SUNAT con el TXT del mismo libro y periodo que da hoy el
sistema, línea por línea por CUO y correlativo (campos 2 y 3). Devuelve el veredicto, los totales, las líneas modificadas campo por campo, las
que no se anotaron, las que solo están en lo presentado y las líneas listas para el PLE del periodo de anotación con su indicador de estado
(último campo): 9 si la línea se anotó y cambió; 8 si no se anotó (Diario, Mayor y Ventas). En el Registro de Compras no existe el 8: va 6 si
el comprobante se emitió dentro de los 12 meses anteriores al periodo de anotación y 7 si es más antiguo (sin derecho a crédito fiscal).
Las líneas solo presentadas no generan línea: el contador las revisa una por una. Los importes se comparan como números (100 = 100.00).
Funciones puras: no leen la base."""
import re
from decimal import Decimal, InvalidOperation

DIARIO = ['Periodo', 'CUO', 'Correlativo', 'Cuenta contable', 'Unidad de operación', 'Centro de costos', 'Moneda', 'Tipo doc. emisor',
          'N.° doc. emisor', 'Tipo de comprobante', 'Serie', 'Número', 'Fecha contable', 'Fecha de vencimiento', 'Fecha de operación', 'Glosa',
          'Glosa referencial', 'Debe', 'Haber', 'Dato estructurado', 'Estado']
COMPRAS = ['Periodo', 'CUO', 'Correlativo', 'Fecha de emisión', 'Fecha de vencimiento o pago', 'Tipo de comprobante', 'Serie', 'Año DUA/DSI',
           'Número', 'Número final', 'Tipo doc. proveedor', 'N.° doc. proveedor', 'Proveedor', 'Base gravada con crédito', 'IGV de la base gravada',
           'Base mixta', 'IGV de la base mixta', 'Base sin derecho a crédito', 'IGV sin derecho', 'No gravadas', 'ISC', 'ICBPER', 'Otros conceptos',
           'Importe total', 'Moneda', 'Tipo de cambio', 'Fecha del comprobante que se modifica', 'Tipo del comprobante que se modifica',
           'Serie del comprobante que se modifica', 'Dependencia aduanera', 'Número del comprobante que se modifica', 'Fecha de la constancia de detracción',
           'N.° de la constancia de detracción', 'Marca de retención', 'Clasificación de bienes y servicios', 'Contrato o proyecto',
           'Error 1: tipo de cambio', 'Error 2: proveedor no habido', 'Error 3: renuncia a la exoneración', 'Error 4: DNI con RUC',
           'Cancelado con medio de pago', 'Estado']
VENTAS = ['Periodo', 'CUO', 'Correlativo', 'Fecha de emisión', 'Fecha de vencimiento o pago', 'Tipo de comprobante', 'Serie', 'Número',
          'Número final', 'Tipo doc. cliente', 'N.° doc. cliente', 'Cliente', 'Valor de exportación', 'Base gravada', 'Descuento de la base',
          'IGV o IPM', 'Descuento del IGV', 'Exonerada', 'Inafecta', 'ISC', 'Base IVAP', 'IVAP', 'ICBPER', 'Otros conceptos', 'Importe total',
          'Moneda', 'Tipo de cambio', 'Fecha del comprobante que se modifica', 'Tipo del comprobante que se modifica',
          'Serie del comprobante que se modifica', 'Número del comprobante que se modifica', 'Contrato o proyecto', 'Error 1: tipo de cambio',
          'Cancelado con medio de pago', 'Estado']
# libro: (nombres de los campos, campos de importe por posición desde 0 con su nombre)
FORMATO = {'050100': (DIARIO, [(17, 'debe'), (18, 'haber')]), '060100': (DIARIO, [(17, 'debe'), (18, 'haber')]),
           '080100': (COMPRAS, [(13, 'base'), (14, 'igv'), (23, 'total')]),
           '140100': (VENTAS, [(12, 'exportacion'), (13, 'base'), (15, 'igv'), (24, 'total')])}
FECHA = re.compile(r'^(\d{2})/(\d{2})/(\d{4})$')


def filas(texto: str) -> list[list[str]]:
    """Registros del TXT: una línea por registro, campos separados por «|» y el último «|» de cierre."""
    salida = []
    for linea in texto.splitlines():
        linea = linea.strip()
        if linea:
            campos = linea.split('|')
            salida.append(campos[:-1] if campos[-1] == '' else campos)
    return salida


def numero(v: str) -> Decimal | None:
    try:
        return Decimal(v.strip() or '0')
    except InvalidOperation:
        return None


def iguales(a: str, b: str, es_importe: bool) -> bool:
    if es_importe:
        x, y = numero(a), numero(b)
        if x is not None and y is not None:
            return x == y
    return a.strip() == b.strip()


def indicador_nuevo(libro: str, fila: list[str], anotacion: str) -> str:
    """8 para lo no anotado; en Compras 6 o 7 según los meses entre la emisión (campo 4) y el periodo de anotación."""
    if libro != '080100':
        return '8'
    m = FECHA.match(fila[3].strip()) if len(fila) > 3 else None
    if not m:
        return '6'
    meses = int(anotacion[:4]) * 12 + int(anotacion[5:]) - (int(m[3]) * 12 + int(m[2]))
    return '6' if meses <= 12 else '7'


def _indice(registros: list[list[str]], quien: str, avisos: list[str]) -> dict[tuple[str, str], list[str]]:
    indice: dict[tuple[str, str], list[str]] = {}
    for n, f in enumerate(registros, 1):
        if len(f) < 3:
            avisos.append(f'el registro {n} {quien} no tiene CUO y correlativo: no se compara')
            continue
        clave = (f[1].strip(), f[2].strip())
        if clave in indice:
            avisos.append(f'el CUO {clave[0]} correlativo {clave[1]} se repite {quien}: se compara el primero')
            continue
        indice[clave] = f
    return indice


def _total(registros, importes) -> dict[str, Decimal]:
    return {nombre: sum((numero(f[i]) or Decimal(0) for f in registros if len(f) > i), Decimal(0)) for i, nombre in importes}


def _anotada(fila: list[str], anotacion: str, indicador: str, largo: int) -> str:
    f = (fila + [''] * largo)[:largo]
    f[0], f[-1] = anotacion.replace('-', '') + '00', indicador
    return '|'.join(f) + '|'


def comparar(libro: str, periodo: str, presentado: str, actual: str, anotacion: str) -> dict:
    """Resultado de la comparación de los dos TXT del libro y periodo; anotacion es el periodo (AAAA-MM) donde se anotan los ajustes."""
    nombres, importes = FORMATO[libro]
    es_importe = {i for i, _ in importes}
    avisos: list[str] = []
    a_reg, b_reg = filas(presentado), filas(actual)
    p = periodo.replace('-', '') + '00'
    for quien, regs in (('en lo presentado', a_reg), ('en el sistema', b_reg)):
        otros = sorted({f[0].strip() for f in regs if len(f) >= 3 and f[0].strip() != p})
        if otros:
            avisos.append(f'hay registros de otro periodo {quien} ({", ".join(otros[:3])}): revise que sea el libro del periodo {periodo}')
        largos = {len(f) for f in regs if len(f) >= 3}
        if largos and largos != {len(nombres)}:
            avisos.append(f'hay registros {quien} con un número de campos distinto de {len(nombres)} (estructura del libro {libro})')
    a, b = _indice(a_reg, 'en lo presentado', avisos), _indice(b_reg, 'en el sistema', avisos)
    modificados, no_anotados, lineas = [], [], []
    for clave, fb in b.items():
        fa = a.get(clave)
        if fa is None:
            ind = indicador_nuevo(libro, fb, anotacion)
            no_anotados.append({'cuo': clave[0], 'correlativo': clave[1], 'indicador': ind})
            lineas.append(_anotada(fb, anotacion, ind, len(nombres)))
            continue
        cambios = []
        for i in range(1, max(len(fa), len(fb)) - 1):
            va, vb = (fa[i] if i < len(fa) else ''), (fb[i] if i < len(fb) else '')
            if not iguales(va, vb, i in es_importe):
                cambios.append({'campo': i + 1, 'nombre': nombres[i] if i < len(nombres) else f'Campo {i + 1}', 'presentado': va.strip(), 'actual': vb.strip()})
        if cambios:
            modificados.append({'cuo': clave[0], 'correlativo': clave[1], 'cambios': cambios})
            lineas.append(_anotada(fb, anotacion, '9', len(nombres)))
    solo = [{'cuo': c[0], 'correlativo': c[1]} for c in a if c not in b]
    ta, tb = _total(a_reg, importes), _total(b_reg, importes)
    q = Decimal('0.01')
    return {'veredicto': 'validado' if not (modificados or no_anotados or solo) else 'diferencias', 'avisos': avisos,
            'registros': {'presentado': len(a_reg), 'actual': len(b_reg)},
            'totales': [{'importe': n, 'presentado': str(ta[n].quantize(q)), 'actual': str(tb[n].quantize(q)), 'diferencia': str((tb[n] - ta[n]).quantize(q))}
                        for _, n in importes],
            'modificados': modificados, 'no_anotados': no_anotados, 'solo_presentado': solo, 'lineas': lineas}
