"""Conciliación de la propuesta SIRE con lo registrado (funciones puras, comunes a Compras y Ventas sin que una dependa de la otra).
Llave: documento del proveedor o cliente, tipo, serie y número."""
from decimal import Decimal

CAMPOS = (('fecha_emision', 'fecha de emisión'), ('base_gravada', 'base gravada'), ('igv', 'IGV'), ('total', 'total'))


def llave(x: dict) -> str:
    return f"{x['documento_contraparte']}|{x['tipo_comprobante']}|{x['serie']}|{x['numero'].lstrip('0') or '0'}"


def conciliar(sire: list[dict], nexia: list[dict], registro: str = 'compra') -> list[dict]:
    """Un renglón por comprobante: conciliado, diferencia, falta_en_nexia (está en SIRE) o falta_en_sire (solo en NEX.IA).
    Compara los importes en la moneda del comprobante. registro: 'compra' o 'venta' (nombre de las claves de NEX.IA)."""
    propios = {llave(x): x for x in nexia}
    salida = []
    for s in sire:
        n = propios.pop(llave(s), None)
        difs = [] if n is None else [f'{nombre}: SIRE {s[c]} · NEX.IA {n[c]}' for c, nombre in CAMPOS
                                       if (Decimal(str(s[c])) != Decimal(str(n[c])) if c != 'fecha_emision' else str(s[c]) != str(n[c]))]
        estado = 'falta_en_nexia' if n is None else ('diferencia' if difs else 'conciliado')
        salida.append(_fila(estado, s, n, difs, registro))
    for n in propios.values():
        salida.append(_fila('falta_en_sire', None, n, [], registro))
    return salida


def _fila(estado: str, s: dict | None, n: dict | None, difs: list[str], registro: str) -> dict:
    x = s or n
    return {'estado': estado, 'sire_id': s['id'] if s else None, f'{registro}_id': n['id'] if n else None,
            f'{registro}_estado': n['estado'] if n else None, 'documento_contraparte': x['documento_contraparte'],
            'nombre_contraparte': x['nombre_contraparte'], 'tipo_comprobante': x['tipo_comprobante'], 'serie': x['serie'], 'numero': x['numero'],
            'fecha_emision': str(x['fecha_emision']), 'total_sire': s['total'] if s else None, 'total_nexia': n['total'] if n else None,
            'diferencias': difs}
