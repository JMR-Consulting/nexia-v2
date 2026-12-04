import uuid

from tests.integration.utils import manufactura
from tests.integration.utils.archivos import texto_pdf
from tests.integration.utils.datos import cabecera, empresa, token, usuario_con_rol


def test_vale_de_envio_de_paquetes_para_el_taller(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = manufactura.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    o = manufactura.op(cliente, t, m)
    manufactura.con_paquetes(cliente, t, o)
    manufactura.cortado(cliente, t, o)
    s = manufactura.orden_servicio(cliente, t, o)
    r = cliente.post(f"/api/manufactura/ordenes-servicio/{s['id']}/envios", json={'fecha': '2026-12-04', 'guia': 'T001-15', 'paquetes': [1, 3]}, headers=cabecera(t))
    envio = r.json()['paquetes'][0]['envio_id']
    r = cliente.get(f"/api/manufactura/ordenes-servicio/{s['id']}/envios/{envio}/pdf", headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))))
    assert (r.status_code, r.headers['content-type'], r.headers['content-disposition']) == (200, 'application/pdf', 'inline; filename="envio_OST-1_T001-15.pdf"')
    texto = texto_pdf(r.content)
    esperados = ('Envío de paquetes al taller', e['razon_social'], 'Guía T001-15 · 2026-12-04', 'Taller: Confecciones Norte S.A.C. (RUC 20512345671)',
                 'Orden de servicio OST-1 · Costura · OP OPR-1', '001 NAVY S 1 al 150 94981 150', '003 NAVY M 301 al 450 94981 150', '2 paquetes', 'Total 300 prendas',
                 'Recibido por el taller')
    assert [x for x in esperados if x not in texto] == []


def test_envio_inexistente_404_uuid_invalido_422_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = manufactura.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    s = manufactura.orden_servicio(cliente, t, manufactura.op(cliente, t, m))
    r = cliente.get(f"/api/manufactura/ordenes-servicio/{s['id']}/envios/{uuid.uuid4()}/pdf", headers=cabecera(t))
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'envío inexistente en la orden de servicio'})
    assert cliente.get(f"/api/manufactura/ordenes-servicio/{s['id']}/envios/no-uuid/pdf", headers=cabecera(t)).status_code == 422
    r = cliente.get(f"/api/manufactura/ordenes-servicio/{s['id']}/envios/{uuid.uuid4()}/pdf")
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
