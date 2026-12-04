import uuid

from tests.integration.utils import agro
from tests.integration.utils.datos import cabecera, empresa, token, usuario_con_rol


def test_el_pallet_lleva_a_su_orden_y_al_lote_de_recepcion(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    m, p = agro.cerrado(cliente, url_admin_bd, e, t)
    a = agro.pallet(cliente, t, p)
    r = cliente.get(f"/api/agro/pallets/{a['id']}", headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))))
    assert (r.status_code, r.json()) == (200, {'id': a['id'], 'codigo': 'PL-001', 'fecha': '2026-12-07', 'camara': 'C1', 'cajas': 20, 'kilos': '500.000', 'despacho': None,
                                               'detalle': [{'proceso': 'OPA-1', 'presentacion': 'CJ-25', 'calibre': 'G', 'categoria': 'EXTRA', 'cajas': 20, 'kilos': '500.000'}],
                                               'origen': [{'proceso': 'OPA-1', 'recepcion': 'TBR-1', 'fecha': '2026-12-02', 'origen': 'acopio',
                                                           'productor': 'Agrícola Valle Sur S.A.C.', 'fundo': None, 'lote_campo': None}]})


def test_otra_empresa_404_uuid_invalido_422_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    m, p = agro.cerrado(cliente, url_admin_bd, e, t)
    a = agro.pallet(cliente, t, p)
    otra = empresa(url_admin_bd)
    agro.activar(url_admin_bd, otra)
    for i in (a['id'], str(uuid.uuid4())):
        r = cliente.get(f'/api/agro/pallets/{i}', headers=cabecera(token(cliente, otra['admin'])))
        assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'pallet inexistente'})
    assert cliente.get('/api/agro/pallets/PL-001', headers=cabecera(t)).status_code == 422
    assert cliente.get(f"/api/agro/pallets/{a['id']}").status_code == 401
