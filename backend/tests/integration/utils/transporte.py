"""Datos de prueba del módulo Transporte (D-207): el módulo activo, el centro CIF de cada unidad, unidades y viajes (no son lo que se prueba)."""
from tests.integration.utils.datos import cabecera, ejecutar

UNIDAD = {'placa': 'ABC-123', 'tipo': 'tracto', 'descripcion': 'Tracto Volvo FH 460', 'capacidad_t': '30.00', 'centro_costo': 'U01', 'odometro': '120000.0'}
VIAJE = {'conductor': 'Juan Pérez Rojas', 'origen': 'Lima', 'destino': 'Arequipa', 'carga': 'Harina de trigo', 'toneladas': '28.00', 'flete': '6500.00',
         'salida': '2026-03-02', 'odometro_salida': '120000.0'}


def activar(url: str, e: dict) -> None:
    ejecutar(url, """INSERT INTO modulo_empresa (empresa_id, modulo, edicion, estado, fecha_corte, vigencia)
                     VALUES (%s, 'transporte', 'enterprise', 'activo', '2026-01-01', daterange('2026-01-01', NULL)) RETURNING modulo""", (e['id'],))


def centro(cliente_http, t: str, codigo: str = 'U01') -> None:
    r = cliente_http.post('/api/maestros/centros_costo', json={'codigo': codigo, 'nombre': f'Unidad {codigo}', 'destino': 'produccion', 'cif': True}, headers=cabecera(t))
    assert r.status_code == 201, r.text


def unidad(cliente_http, t: str, **cambios) -> dict:
    r = cliente_http.post('/api/transporte/unidades', json={**UNIDAD, **cambios}, headers=cabecera(t))
    assert r.status_code == 201, r.text
    return r.json()


def viaje(cliente_http, t: str, unidad_id: str, **cambios) -> dict:
    r = cliente_http.post('/api/transporte/viajes', json={**VIAJE, 'unidad_id': unidad_id, **cambios}, headers=cabecera(t))
    assert r.status_code == 201, r.text
    return r.json()


def cerrar(cliente_http, t: str, viaje_id: str, llegada: str, odometro: str) -> dict:
    r = cliente_http.post(f'/api/transporte/viajes/{viaje_id}/cierre', json={'llegada': llegada, 'odometro_llegada': odometro}, headers=cabecera(t))
    assert r.status_code == 200, r.text
    return r.json()


def flota(url: str, cliente_http, e: dict, t: str) -> dict:
    """Transporte activo con la unidad ABC-123 en el centro CIF U01."""
    activar(url, e)
    centro(cliente_http, t)
    return unidad(cliente_http, t)
