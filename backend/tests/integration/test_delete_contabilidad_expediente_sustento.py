import uuid

from tests.integration.utils import expedientes as x
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol


def test_quita_el_sustento_y_conserva_el_archivo_que_ampara_otro_comprobante(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    c = x.compra(cliente, url_admin_bd, e, t)
    d = x.compra(cliente, url_admin_bd, e, t, numero='124', m=c['maestros'])
    s = x.adjuntar(cliente, t, c['id'], 'orden_compra')['archivos'][0]['id']
    x.adjuntar(cliente, t, d['id'], 'orden_compra')
    g = x.adjuntar(cliente, t, c['id'], 'correo', x.EML, 'c.eml')['archivos'][1]['id']
    r = cliente.delete(f"/api/contabilidad/expedientes/{c['id']}/sustentos/{s}", headers=cabecera(t))
    assert (r.status_code, r.content) == (204, b'')
    assert ejecutar(url_admin_bd, """SELECT (SELECT count(*) FROM ctb_sustento WHERE documento_id = %s), (SELECT count(*) FROM ctb_sustento WHERE documento_id = %s),
                                            (SELECT count(*) FROM ctb_archivo WHERE empresa_id = %s)""", (c['id'], d['id'], e['id'])) == [(1, 1, 2)]
    # El archivo que ya no ampara nada se borra; la auditoría guarda el sustento quitado
    r = cliente.delete(f"/api/contabilidad/expedientes/{c['id']}/sustentos/{g}", headers=cabecera(t))
    assert r.status_code == 204
    assert ejecutar(url_admin_bd, "SELECT nombre FROM ctb_archivo WHERE empresa_id = %s", (e['id'],)) == [('oc.pdf',)]
    assert ejecutar(url_admin_bd, "SELECT antes ->> 'clase' FROM auditoria WHERE tabla = 'ctb_sustento' AND operacion = 'DELETE' AND empresa_id = %s ORDER BY 1",
                    (e['id'],)) == [('correo',), ('orden_compra',)]


def test_inexistente_o_de_otro_comprobante_404_consulta_403_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    c = x.compra(cliente, url_admin_bd, e, t)
    d = x.compra(cliente, url_admin_bd, e, t, numero='124', m=c['maestros'])
    s = x.adjuntar(cliente, t, c['id'], 'orden_compra')['archivos'][0]['id']
    for documento, sustento in ((d['id'], s), (c['id'], str(uuid.uuid4()))):
        r = cliente.delete(f'/api/contabilidad/expedientes/{documento}/sustentos/{sustento}', headers=cabecera(t))
        assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'sustento inexistente'})
    r = cliente.delete(f"/api/contabilidad/expedientes/{c['id']}/sustentos/{s}", headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))))
    assert r.status_code == 403
    assert cliente.delete(f"/api/contabilidad/expedientes/{c['id']}/sustentos/{s}").status_code == 401
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM ctb_sustento WHERE documento_id = %s', (c['id'],)) == [(1,)]
