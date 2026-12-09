import uuid

from tests.integration.utils import agro
from tests.integration.utils.datos import cabecera, empresa, token, usuario_con_rol


def test_devuelve_el_item_de_la_fruta_propia_o_vacio(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    m = agro.campo(url_admin_bd, cliente, e, t)
    c = token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))
    r = cliente.get(f"/api/agro/productos/{m['paprika']}/fruta-propia", headers=cabecera(c))
    assert (r.status_code, r.json()) == (200, {'item_id': m['paprika'], 'producto': 'PAP-SEC', 'item_propio_id': m['propia'], 'item_propio': 'PAP-PRO',
                                               'descripcion_propio': 'Páprika seca de cosecha propia'})
    r = cliente.get(f"/api/agro/productos/{m['caja10']}/fruta-propia", headers=cabecera(c))
    assert (r.status_code, r.json()) == (200, {'item_id': m['caja10'], 'producto': 'PAP-CJ10', 'item_propio_id': None, 'item_propio': None, 'descripcion_propio': None})


def test_otra_empresa_404_uuid_422_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = agro.preparar(url_admin_bd, e)
    otra = empresa(url_admin_bd)
    agro.activar(url_admin_bd, otra)
    t = token(cliente, otra['admin'])
    for i in (m['paprika'], str(uuid.uuid4())):
        r = cliente.get(f'/api/agro/productos/{i}/fruta-propia', headers=cabecera(t))
        assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'producto inexistente'})
    r = cliente.get('/api/agro/productos/PAP-SEC/fruta-propia', headers=cabecera(t))
    assert (r.status_code, r.json()['detalle'][0]['campo']) == (422, 'item_id')
    r = cliente.get(f"/api/agro/productos/{m['paprika']}/fruta-propia")
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
