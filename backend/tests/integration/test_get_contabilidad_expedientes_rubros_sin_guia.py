from tests.integration.utils.compras import maestros
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token


def test_lista_los_rubros_que_no_piden_guia_del_remitente(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    assert cliente.get('/api/contabilidad/expedientes/rubros-sin-guia', headers=cabecera(t)).json() == []
    ejecutar(url_admin_bd, "INSERT INTO ctb_rubro_sin_guia (empresa_id, rubro_id) SELECT empresa_id, id FROM rubro WHERE empresa_id = %s AND codigo = 'SRV' RETURNING 1", (e['id'],))
    r = cliente.get('/api/contabilidad/expedientes/rubros-sin-guia', headers=cabecera(t))
    assert (r.status_code, r.json()) == (200, [{'codigo': 'SRV', 'nombre': 'Servicios'}])


def test_sin_token_401(cliente, url_admin_bd):
    assert cliente.get('/api/contabilidad/expedientes/rubros-sin-guia').status_code == 401
