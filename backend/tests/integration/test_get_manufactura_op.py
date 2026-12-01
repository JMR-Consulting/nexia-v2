import uuid

from tests.integration.utils import manufactura
from tests.integration.utils.datos import cabecera, empresa, token


def test_devuelve_la_op_con_su_ruta_receta_y_avances(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = manufactura.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    x = manufactura.op(cliente, t, m)
    y = cliente.post(f"/api/manufactura/ops/{x['id']}/avances", json={'fecha': '2026-12-02', 'etapa': 'CORTE', 'entra': '100', 'sale': '98', 'merma': '2'},
                     headers=cabecera(t)).json()
    r = cliente.get(f"/api/manufactura/ops/{x['id']}", headers=cabecera(t))
    assert (r.status_code, r.json()) == (200, y)


def test_otra_empresa_404_uuid_invalido_422_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = manufactura.preparar(url_admin_bd, e)
    x = manufactura.op(cliente, token(cliente, e['admin']), m)
    otra = empresa(url_admin_bd)
    manufactura.activar(url_admin_bd, otra)
    to = token(cliente, otra['admin'])
    for i in (x['id'], str(uuid.uuid4())):
        r = cliente.get(f'/api/manufactura/ops/{i}', headers=cabecera(to))
        assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'OP inexistente'})
    assert cliente.get('/api/manufactura/ops/OPR-1', headers=cabecera(to)).status_code == 422
    assert cliente.get(f"/api/manufactura/ops/{x['id']}").status_code == 401
