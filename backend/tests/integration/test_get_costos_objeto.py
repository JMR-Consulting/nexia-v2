import uuid

from tests.integration.utils import almacenes
from tests.integration.utils.datos import cabecera, empresa, token


def test_libro_de_costos_del_proyecto_por_componente(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = almacenes.maestros(url_admin_bd, e)
    o = almacenes.objeto(url_admin_bd, e)
    t = token(cliente, e['admin'])
    cliente.post('/api/almacenes/saldo-inicial', headers=cabecera(t), json={'fecha': '2026-11-01', 'almacen': 'PRINCIPAL',
                 'lineas': [{'item_id': m['papel'], 'cantidad': '10', 'costo_total': '120.00'}]})
    cliente.post('/api/almacenes/salidas', headers=cabecera(t), json={'fecha': '2026-11-10', 'almacen': 'PRINCIPAL', 'objeto_id': o,
                 'lineas': [{'item_id': m['papel'], 'cantidad': '2'}]})
    r = cliente.get(f'/api/costos/objetos/{o}', headers=cabecera(t))
    x = r.json()
    assert r.status_code == 200
    assert (x['codigo'], x['costo_total'], x['componentes']) == ('PRY-001', '24.00', [{'componente': 'material', 'naturaleza': 'material', 'importe': '24.00'}])
    assert x['movimientos'] == [{'fecha': x['movimientos'][0]['fecha'], 'periodo': '2026-11', 'operacion': 'acumulacion', 'fuente': 'consumo', 'documento': 'VS-1',
                                 'componente': 'material', 'importe': '24.00', 'cantidad': '2.000000'}]


def test_proyecto_de_otra_empresa_responde_404(cliente, url_admin_bd):
    a = empresa(url_admin_bd)
    b = empresa(url_admin_bd)
    o = almacenes.objeto(url_admin_bd, b)
    r = cliente.get(f'/api/costos/objetos/{o}', headers=cabecera(token(cliente, a['admin'])))
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'orden o proyecto inexistente'})


def test_sin_token_responde_401(cliente):
    r = cliente.get(f'/api/costos/objetos/{uuid.uuid4()}')
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
