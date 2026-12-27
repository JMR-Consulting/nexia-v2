"""GET /api/mi-puesto/personas: clientes con su fiado y proveedores con lo que se les debe (D-264)."""
from tests.integration.utils import mi_puesto
from tests.integration.utils.datos import cabecera, empresa, token

URL = '/api/mi-puesto/personas'


def test_saldo_por_cliente_y_proveedor_y_filtro_por_tipo(cliente, url_admin_bd):
    t = token(cliente, empresa(url_admin_bd, edicion='micro')['admin'])
    rosa = mi_puesto.persona(cliente, t, 'Rosa', telefono='51987654321')
    juan = mi_puesto.persona(cliente, t, 'Juan')
    avicola = mi_puesto.persona(cliente, t, 'Avícola Norte', tipo='proveedor')
    mi_puesto.anotar(cliente, t, rosa, 'deuda', '30')
    mi_puesto.anotar(cliente, t, rosa, 'pago', '10')
    x = mi_puesto.anotar(cliente, t, juan, 'deuda', '15')
    cliente.post(f"/api/mi-puesto/deudas/{x['id']}/anulacion", headers=cabecera(t), json={'motivo': 'Se anotó por error'})
    mi_puesto.anotar(cliente, t, avicola, 'deuda', '400')
    r = cliente.get(URL, headers=cabecera(t))
    assert (r.status_code, r.json()) == (200, [
        {'id': juan, 'tipo': 'cliente', 'nombre': 'Juan', 'telefono': None, 'activo': True, 'saldo': '0'},
        {'id': rosa, 'tipo': 'cliente', 'nombre': 'Rosa', 'telefono': '51987654321', 'activo': True, 'saldo': '20.00'},
        {'id': avicola, 'tipo': 'proveedor', 'nombre': 'Avícola Norte', 'telefono': None, 'activo': True, 'saldo': '400.00'}])
    r = cliente.get(URL, headers=cabecera(t), params={'tipo': 'proveedor'})
    assert (r.status_code, [p['nombre'] for p in r.json()]) == (200, ['Avícola Norte'])


def test_otra_empresa_no_ve_las_personas_y_tipo_invalido(cliente, url_admin_bd):
    mi_puesto.persona(cliente, token(cliente, empresa(url_admin_bd, edicion='micro')['admin']), 'Rosa')
    t = token(cliente, empresa(url_admin_bd, edicion='micro')['admin'])
    assert cliente.get(URL, headers=cabecera(t)).json() == []
    assert cliente.get(URL, headers=cabecera(t), params={'tipo': 'socio'}).status_code == 422


def test_sin_modulo_y_sin_token(cliente, url_admin_bd):
    r = cliente.get(URL, headers=cabecera(token(cliente, empresa(url_admin_bd)['admin'])))
    assert (r.status_code, r.json()['codigo']) == (403, 'MODULO')
    assert cliente.get(URL).status_code == 401
