import uuid

from tests.integration.utils import manufactura
from tests.integration.utils.datos import cabecera, empresa, token, usuario_con_rol


def test_devuelve_la_orden_de_corte_con_su_balance_de_tela_y_la_consulta_la_ve(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = manufactura.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    x = manufactura.op(cliente, t, m)
    c = manufactura.corte(cliente, t, x, [{'componente': 'CUERPO', 'item_id': m['tela'], 'partida': 'PTX-7', 'programado': '20'}])
    r = cliente.get(f"/api/manufactura/cortes/{c['id']}", headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))))
    assert (r.status_code, r.json()) == (200, {'id': c['id'], 'registro': 'OCO-1', 'op_id': x['id'], 'op': 'OPR-1', 'tizado': '001', 'fecha': '2026-12-02', 'prendas': 1000,
                                               'estado': 'abierta', 'cierre': None, 'observacion': None,
                                               'telas': [manufactura.sin_movimiento(1, 'CUERPO', m['tela'], 'TEL-JER', 'Jersey 30/1 pima', 'PTX-7', '20.000')],
                                               'atenciones': [], 'tendidos': [], 'mermas': []})


def test_otra_empresa_o_inexistente_404_uuid_invalido_422_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = manufactura.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    x = manufactura.op(cliente, t, m)
    c = manufactura.corte(cliente, t, x, [{'componente': 'CUERPO', 'item_id': m['tela'], 'programado': '20'}])
    otra = empresa(url_admin_bd)
    manufactura.activar(url_admin_bd, otra)
    for i in (c['id'], str(uuid.uuid4())):
        r = cliente.get(f'/api/manufactura/cortes/{i}', headers=cabecera(token(cliente, otra['admin'])))
        assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'orden de corte inexistente'})
    assert cliente.get("/api/manufactura/cortes/1' OR '1'='1", headers=cabecera(t)).status_code == 422
    assert cliente.get(f"/api/manufactura/cortes/{c['id']}").status_code == 401
    assert cliente.get(f"/api/manufactura/cortes/{c['id']}", headers=cabecera('token-falso')).status_code == 401
