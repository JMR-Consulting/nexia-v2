import uuid

from tests.integration.utils import expedientes as x
from tests.integration.utils.datos import cabecera, empresa, token, usuario_con_rol


def test_descarga_el_archivo_como_adjunto_sin_que_el_navegador_lo_interprete(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    c = x.compra(cliente, url_admin_bd, e, t)
    s = x.adjuntar(cliente, t, c['id'], 'guia_transportista', x.XML, 'Guía T001-55.xml')['archivos'][0]['id']
    r = cliente.get(f"/api/contabilidad/expedientes/{c['id']}/sustentos/{s}", headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))))
    assert (r.status_code, r.content, r.headers['content-type'], r.headers['content-disposition'], r.headers['x-content-type-options']) == (
        200, x.XML, 'application/xml', "attachment; filename*=UTF-8''Gu%C3%ADa%20T001-55.xml", 'nosniff')


def test_sustento_de_otro_comprobante_o_empresa_404_uuid_invalido_422_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    c = x.compra(cliente, url_admin_bd, e, t)
    d = x.compra(cliente, url_admin_bd, e, t, numero='124', m=c['maestros'])
    s = x.adjuntar(cliente, t, c['id'], 'orden_compra')['archivos'][0]['id']
    otra = empresa(url_admin_bd)
    for documento, sustento, tk in ((d['id'], s, t), (c['id'], str(uuid.uuid4()), t), (c['id'], s, token(cliente, otra['admin']))):
        r = cliente.get(f'/api/contabilidad/expedientes/{documento}/sustentos/{sustento}', headers=cabecera(tk))
        assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'sustento inexistente'})
    r = cliente.get(f"/api/contabilidad/expedientes/{c['id']}/sustentos/abc", headers=cabecera(t))
    assert (r.status_code, r.json()['codigo']) == (422, 'DATOS')
    assert cliente.get(f"/api/contabilidad/expedientes/{c['id']}/sustentos/{s}").status_code == 401
