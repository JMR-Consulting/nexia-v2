import uuid

from tests.integration.utils import comercial
from tests.integration.utils.datos import cabecera, empresa, token, usuario_con_rol


def test_detalle_del_embarque_para_rol_consulta(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    x = comercial.embarque(cliente, url_admin_bd, e, t)
    r = cliente.get(f"/api/comercial/embarques/{x['id']}", headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))))
    assert (r.status_code, r.json()) == (200, x)


def test_otra_empresa_o_inexistente_404_uuid_invalido_422_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    x = comercial.embarque(cliente, url_admin_bd, e, token(cliente, e['admin']))
    otra = empresa(url_admin_bd)
    comercial.activar(url_admin_bd, otra)
    t = token(cliente, otra['admin'])
    for i in (x['id'], str(uuid.uuid4())):
        r = cliente.get(f'/api/comercial/embarques/{i}', headers=cabecera(t))
        assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'embarque inexistente'})
    r = cliente.get('/api/comercial/embarques/EMB-1', headers=cabecera(t))
    assert (r.status_code, r.json()['codigo']) == (422, 'DATOS')
    assert cliente.get(f"/api/comercial/embarques/{x['id']}").status_code == 401
