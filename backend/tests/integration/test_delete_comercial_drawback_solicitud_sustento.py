import uuid

from tests.integration.utils import comercial
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol


def test_quita_el_documento_y_borra_el_archivo_si_no_ampara_otra_solicitud(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    s = comercial.drawback(cliente, t, comercial.embarcado(cliente, url_admin_bd, e, t)['id'], comercial.insumo(cliente, url_admin_bd, e, t))
    url = f"/api/comercial/drawback/solicitudes/{s['id']}/sustentos"
    a = cliente.post(url, headers=cabecera(t), data={'clase': 'solicitud'}, files={'archivo': ('a.pdf', b'%PDF-1.4 a', 'application/pdf')}).json()['documentos'][0]['archivos'][0]
    cliente.post(url, headers=cabecera(t), data={'clase': 'solicitud'}, files={'archivo': ('b.pdf', b'%PDF-1.4 b', 'application/pdf')})
    r = cliente.delete(f"{url}/{a['id']}", headers=cabecera(t))
    assert (r.status_code, r.content) == (204, b'')
    assert ejecutar(url_admin_bd, """SELECT a.nombre FROM com_drawback_sustento s JOIN com_drawback_archivo a ON a.id = s.archivo_id
                                     WHERE s.documento_id = %s""", (s['id'],)) == [('b.pdf',)]
    assert ejecutar(url_admin_bd, 'SELECT nombre FROM com_drawback_archivo WHERE empresa_id = %s', (e['id'],)) == [('b.pdf',)]


def test_resuelta_no_se_modifica_409_inexistente_404_consulta_403_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    s = comercial.drawback(cliente, t, comercial.embarcado(cliente, url_admin_bd, e, t)['id'], comercial.insumo(cliente, url_admin_bd, e, t))
    x = comercial.expediente_completo(cliente, t, s['id'])
    url = f"/api/comercial/drawback/solicitudes/{s['id']}/sustentos/{x['documentos'][0]['archivos'][0]['id']}"
    r = cliente.delete(f"/api/comercial/drawback/solicitudes/{s['id']}/sustentos/{uuid.uuid4()}", headers=cabecera(t))
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'documento del expediente inexistente'})
    assert cliente.delete(url, headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta')))).status_code == 403
    assert cliente.delete(url).status_code == 401
    assert cliente.post(f"/api/comercial/drawback/solicitudes/{s['id']}/resolucion", json={'estado': 'aprobada', 'fecha': '2026-12-10', 'resolucion': 'RES-1',
                                                                                          'aprobado': '100.80'}, headers=cabecera(t)).status_code == 200
    r = cliente.delete(url, headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'ESTADO', 'mensaje': 'la solicitud 118-2026-13-000123 ya está aprobada: su expediente no se modifica'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM com_drawback_sustento WHERE documento_id = %s', (s['id'],)) == [(5,)]
