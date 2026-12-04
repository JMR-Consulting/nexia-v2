import uuid

from tests.integration.utils import agro
from tests.integration.utils.datos import cabecera, empresa, token, usuario_con_rol


def test_el_despacho_con_su_packing_list(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    m, p = agro.cerrado(cliente, url_admin_bd, e, t)
    x = cliente.post('/api/agro/despachos', json={**agro.DESPACHO, 'pallets': [agro.pallet(cliente, t, p)['id']]}, headers=cabecera(t)).json()
    r = cliente.get(f"/api/agro/despachos/{x['id']}", headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))))
    assert (r.status_code, r.json()) == (200, x)


def test_otra_empresa_404_uuid_invalido_422_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    m, p = agro.cerrado(cliente, url_admin_bd, e, t)
    x = cliente.post('/api/agro/despachos', json={**agro.DESPACHO, 'pallets': [agro.pallet(cliente, t, p)['id']]}, headers=cabecera(t)).json()
    otra = empresa(url_admin_bd)
    agro.activar(url_admin_bd, otra)
    for i in (x['id'], str(uuid.uuid4())):
        r = cliente.get(f'/api/agro/despachos/{i}', headers=cabecera(token(cliente, otra['admin'])))
        assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'despacho inexistente'})
    assert cliente.get('/api/agro/despachos/DPA-1', headers=cabecera(t)).status_code == 422
    assert cliente.get(f"/api/agro/despachos/{x['id']}").status_code == 401
