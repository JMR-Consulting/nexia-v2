import uuid

from tests.integration.utils import comercial
from tests.integration.utils.datos import cabecera, empresa, token, usuario_con_rol


def test_descarga_el_archivo_tal_como_se_subio(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    s = comercial.drawback(cliente, t, comercial.embarcado(cliente, url_admin_bd, e, t)['id'], comercial.insumo(cliente, url_admin_bd, e, t))
    r = cliente.post(f"/api/comercial/drawback/solicitudes/{s['id']}/sustentos", headers=cabecera(t), data={'clase': 'solicitud'},
                     files={'archivo': ('Solicitud 000123 ñ.pdf', b'%PDF-1.4 solicitud', 'application/pdf')})
    sid = r.json()['documentos'][0]['archivos'][0]['id']
    r = cliente.get(f"/api/comercial/drawback/solicitudes/{s['id']}/sustentos/{sid}", headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))))
    assert (r.status_code, r.content, r.headers['content-type'], r.headers['content-disposition'], r.headers['x-content-type-options']) == (
        200, b'%PDF-1.4 solicitud', 'application/pdf', "attachment; filename*=UTF-8''Solicitud%20000123%20%C3%B1.pdf", 'nosniff')


def test_de_otra_solicitud_o_inexistente_404_id_invalido_422_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    x = comercial.embarcado(cliente, url_admin_bd, e, t)
    i = comercial.insumo(cliente, url_admin_bd, e, t)
    s = comercial.drawback(cliente, t, x['id'], i)
    r = cliente.post(f"/api/comercial/drawback/solicitudes/{s['id']}/sustentos", headers=cabecera(t), data={'clase': 'solicitud'},
                     files={'archivo': ('s.pdf', b'%PDF-1.4 solicitud', 'application/pdf')})
    sid = r.json()['documentos'][0]['archivos'][0]['id']
    for url in (f"/api/comercial/drawback/solicitudes/{uuid.uuid4()}/sustentos/{sid}", f"/api/comercial/drawback/solicitudes/{s['id']}/sustentos/{uuid.uuid4()}"):
        r = cliente.get(url, headers=cabecera(t))
        assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'documento del expediente inexistente'}), url
    assert cliente.get(f"/api/comercial/drawback/solicitudes/{s['id']}/sustentos/x", headers=cabecera(t)).status_code == 422
    assert cliente.get(f"/api/comercial/drawback/solicitudes/{s['id']}/sustentos/{sid}").status_code == 401
