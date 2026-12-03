import uuid

from tests.integration.utils import manufactura
from tests.integration.utils.datos import cabecera, empresa, token, usuario_con_rol


def test_devuelve_la_liquidacion_y_404_si_la_op_no_esta_liquidada(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = manufactura.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    x = manufactura.op(cliente, t, m)
    c = token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))
    r = cliente.get(f"/api/manufactura/ops/{x['id']}/liquidacion", headers=cabecera(c))
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'la OP OPR-1 no está liquidada'})
    manufactura.terminada(cliente, t, x)
    cliente.post(f"/api/manufactura/ops/{x['id']}/liquidacion", json={'fecha': '2026-12-06'}, headers=cabecera(t))
    r = cliente.get(f"/api/manufactura/ops/{x['id']}/liquidacion", headers=cabecera(c))
    assert (r.status_code, r.json()) == (200, {'registro': 'LOP-1', 'fecha': '2026-12-06', 'op': 'OPR-1', 'producto': 'POLO-PIMA', 'unidad': 'NIU', 'buenas': '960.000',
                                               'segundas': '25.000', 'merma': '15.000', 'minutos': '0.0',
                                               'costo': {'material': '0.00', 'mano_obra': '0.00', 'servicio': '0.00', 'cif_variable': '0.00', 'cif_fijo': '0.00',
                                                         'total': '0.00'}, 'costo_unitario': '0.0000', 'por_partes': {'cantidad': '0.000', 'costo': '0.00'},
                                               'ingreso': None, 'ingreso_segundas': None, 'observacion': None})


def test_otra_empresa_404_uuid_invalido_422_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = manufactura.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    x = manufactura.op(cliente, t, m)
    otra = empresa(url_admin_bd)
    manufactura.activar(url_admin_bd, otra)
    for i in (x['id'], str(uuid.uuid4())):
        r = cliente.get(f'/api/manufactura/ops/{i}/liquidacion', headers=cabecera(token(cliente, otra['admin'])))
        assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'OP inexistente'})
    assert cliente.get('/api/manufactura/ops/abc/liquidacion', headers=cabecera(t)).status_code == 422
    assert cliente.get(f"/api/manufactura/ops/{x['id']}/liquidacion").status_code == 401
