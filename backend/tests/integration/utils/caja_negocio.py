"""Utilidad: negocio configurado con sus conceptos y colaboradores para las pruebas de la Caja del negocio (D-259) que no tratan de crearlos."""
from tests.integration.utils.datos import cabecera


def negocio(cliente_http, t: str, giro: str = 'servicio') -> dict:
    """Configura el negocio y crea un concepto de venta con precio (Corte, S/ 25), uno sin precio (Tinte), un gasto (Luz) y un colaborador."""
    r = cliente_http.put('/api/caja-negocio/configuracion', headers=cabecera(t), json={'nombre': 'Barbería de prueba', 'giro': giro})
    assert r.status_code == 200, r.text
    ids = {}
    for clave, cuerpo in (('corte', {'tipo': 'venta', 'nombre': 'Corte', 'precio': '25.00'}), ('tinte', {'tipo': 'venta', 'nombre': 'Tinte'}),
                          ('luz', {'tipo': 'gasto', 'nombre': 'Luz'})):
        r = cliente_http.post('/api/caja-negocio/conceptos', headers=cabecera(t), json=cuerpo)
        assert r.status_code == 201, r.text
        ids[clave] = r.json()['id']
    r = cliente_http.post('/api/caja-negocio/colaboradores', headers=cabecera(t), json={'nombre': 'Mario'})
    assert r.status_code == 201, r.text
    ids['mario'] = r.json()['id']
    return ids


def anotar(cliente_http, t: str, concepto_id: str, fecha: str, medio: str = 'efectivo', **otros) -> dict:
    r = cliente_http.post('/api/caja-negocio/movimientos', headers=cabecera(t), json={'fecha': fecha, 'concepto_id': concepto_id, 'medio': medio, **otros})
    assert r.status_code == 201, r.text
    return r.json()
