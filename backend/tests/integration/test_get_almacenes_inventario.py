import uuid

from tests.integration.utils import almacenes
from tests.integration.utils.datos import cabecera, empresa, token, usuario_con_rol


def test_detalle_del_inventario_para_rol_consulta(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = almacenes.maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    almacenes.comprar(cliente, t, m, '100', '2000.00')
    v = almacenes.inventario(cliente, t)
    r = cliente.get(f"/api/almacenes/inventarios/{v['id']}", headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))))
    assert (r.status_code, r.json()) == (200, v)


def test_otra_empresa_o_inexistente_404_uuid_422_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    almacenes.maestros(url_admin_bd, e)
    v = almacenes.inventario(cliente, token(cliente, e['admin']))
    otra = empresa(url_admin_bd)
    t = token(cliente, otra['admin'])
    for i in (v['id'], str(uuid.uuid4())):
        r = cliente.get(f'/api/almacenes/inventarios/{i}', headers=cabecera(t))
        assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'inventario inexistente'})
    r = cliente.get('/api/almacenes/inventarios/1', headers=cabecera(t))
    assert (r.status_code, r.json()['detalle'][0]['campo']) == (422, 'inventario_id')
    r = cliente.get(f"/api/almacenes/inventarios/{v['id']}")
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
