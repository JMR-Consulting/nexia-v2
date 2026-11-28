import uuid

from tests.integration.utils import confeccion
from tests.integration.utils.archivos import texto_pdf
from tests.integration.utils.datos import cabecera, empresa, token


def test_pdf_de_la_solicitud_para_el_cliente(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    o = confeccion.recibida(cliente, url_admin_bd, e, t)
    s = cliente.post(f"/api/confeccion/ordenes/{o['id']}/reposiciones", headers=cabecera(t), json={'fecha': '2026-11-29', 'lineas': [
        {'paquete': 1, 'pieza': 'manga', 'motivo': 'fallada', 'cantidad': 1}]}).json()
    r = cliente.get(f"/api/confeccion/reposiciones/{s['id']}/pdf", headers=cabecera(t))
    assert (r.status_code, r.headers['content-type'], r.headers['content-disposition']) == (200, 'application/pdf', 'inline; filename="reposicion_SRP-1.pdf"')
    texto = texto_pdf(r.content)
    assert [x for x in ('Solicitud de reposición de piezas SRP-1', 'Exportadora S.A.C.', 'MANGA', 'Fallada en la recepción', 'Total pendiente: 1 piezas') if x not in texto] == []


def test_solicitud_inexistente_responde_404(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    r = cliente.get(f'/api/confeccion/reposiciones/{uuid.uuid4()}/pdf', headers=cabecera(token(cliente, e['admin'])))
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'solicitud de reposición inexistente'})


def test_sin_token_responde_401(cliente):
    r = cliente.get(f'/api/confeccion/reposiciones/{uuid.uuid4()}/pdf')
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
