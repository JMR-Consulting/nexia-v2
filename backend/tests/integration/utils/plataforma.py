"""Utilidad: una empresa con movimiento mínimo para las consultas de la plataforma (no es lo que se prueba)."""
from tests.integration.utils import almacenes
from tests.integration.utils.datos import cabecera


def movimiento(cliente_http, url: str, e: dict, t: str) -> dict:
    """Almacenes con sus maestros; saldo inicial de 10 PAP-A4 a S/ 120.00 el 2026-11-01 y vale de salida VS-1 de 3 unidades (S/ 36.00) al proyecto
    PRY-001 el 2026-11-10."""
    m = almacenes.maestros(url, e)
    o = almacenes.objeto(url, e)
    r = cliente_http.post('/api/almacenes/saldo-inicial', headers=cabecera(t), json={'fecha': '2026-11-01', 'almacen': 'PRINCIPAL',
                          'lineas': [{'item_id': m['papel'], 'cantidad': '10', 'costo_total': '120.00'}]})
    assert r.status_code == 201, r.text
    s = cliente_http.post('/api/almacenes/salidas', headers=cabecera(t), json={'fecha': '2026-11-10', 'almacen': 'PRINCIPAL', 'objeto_id': o,
                          'lineas': [{'item_id': m['papel'], 'cantidad': '3'}]})
    assert s.status_code == 201, s.text
    return {**m, 'objeto': o, 'inicial': r.json(), 'vale': s.json()}
