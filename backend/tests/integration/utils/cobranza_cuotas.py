"""Utilidad: junta configurada con su pabellón, dos puestos y sus cuotas para las pruebas de la Cobranza de cuotas (D-260) que no tratan de crearlos."""
from tests.integration.utils.datos import cabecera


def junta(cliente_http, t: str) -> dict:
    """Pabellón A con los puestos A-01 y A-02; cuotas mensuales Mantenimiento (S/ 40) y Vigilancia (S/ 15)."""
    r = cliente_http.put('/api/cobranza-cuotas/configuracion', headers=cabecera(t), json={'nombre': 'Junta de prueba', 'asociado': 'puesto', 'grupo': 'pabellon'})
    assert r.status_code == 200, r.text
    ids = {'pabellon_a': _crear(cliente_http, t, '/grupos', {'nombre': 'Pabellón A'})}
    ids['a01'] = _crear(cliente_http, t, '/asociados', {'codigo': 'A-01', 'nombre': 'Rosa Quispe', 'grupo_id': ids['pabellon_a'], 'telefono': '51987000001'})
    ids['a02'] = _crear(cliente_http, t, '/asociados', {'codigo': 'A-02', 'nombre': 'Juan Pérez', 'grupo_id': ids['pabellon_a']})
    ids['mantenimiento'] = _crear(cliente_http, t, '/cuotas', {'nombre': 'Mantenimiento', 'importe': '40.00', 'periodicidad': 'mensual'})
    ids['vigilancia'] = _crear(cliente_http, t, '/cuotas', {'nombre': 'Vigilancia', 'importe': '15.00', 'periodicidad': 'mensual'})
    return ids


def _crear(cliente_http, t: str, ruta: str, cuerpo: dict) -> str:
    r = cliente_http.post('/api/cobranza-cuotas' + ruta, headers=cabecera(t), json=cuerpo)
    assert r.status_code == 201, r.text
    return r.json()['id']


def generar(cliente_http, t: str, fecha: str) -> dict:
    r = cliente_http.post('/api/cobranza-cuotas/cargos/generacion', headers=cabecera(t), json={'fecha': fecha})
    assert r.status_code == 200, r.text
    return r.json()


def cobrar(cliente_http, t: str, asociado_id: str, importe: str, fecha: str = '2026-12-20', medio: str = 'efectivo') -> dict:
    r = cliente_http.post('/api/cobranza-cuotas/cobros', headers=cabecera(t), json={'asociado_id': asociado_id, 'fecha': fecha, 'medio': medio, 'importe': importe})
    assert r.status_code == 201, r.text
    return r.json()
