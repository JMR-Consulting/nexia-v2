import uuid

from tests.integration.utils import comercial
from tests.integration.utils.datos import cabecera, empresa, token


def test_muestra_la_solicitud_con_sus_embarques(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    s = comercial.drawback(cliente, t, comercial.embarcado(cliente, url_admin_bd, e, t)['id'], comercial.insumo(cliente, url_admin_bd, e, t))
    r = cliente.get(f"/api/comercial/drawback/solicitudes/{s['id']}", headers=cabecera(t))
    assert (r.status_code, r.json()) == (200, s)


def test_inexistente_o_ajena_404_id_invalido_422_sin_token_401(cliente, url_admin_bd):
    e, f = empresa(url_admin_bd), empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    s = comercial.drawback(cliente, t, comercial.embarcado(cliente, url_admin_bd, e, t)['id'], comercial.insumo(cliente, url_admin_bd, e, t))
    r = cliente.get(f'/api/comercial/drawback/solicitudes/{uuid.uuid4()}', headers=cabecera(t))
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'solicitud de drawback inexistente'})
    comercial.activar(url_admin_bd, f)
    r = cliente.get(f"/api/comercial/drawback/solicitudes/{s['id']}", headers=cabecera(token(cliente, f['admin'])))
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'solicitud de drawback inexistente'})
    assert cliente.get("/api/comercial/drawback/solicitudes/1' OR '1'='1", headers=cabecera(t)).status_code == 422
    assert cliente.get(f"/api/comercial/drawback/solicitudes/{s['id']}").status_code == 401
