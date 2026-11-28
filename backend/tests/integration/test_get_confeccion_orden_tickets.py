import uuid

from tests.integration.utils import confeccion
from tests.integration.utils.archivos import texto_pdf
from tests.integration.utils.datos import cabecera, empresa, token


def test_pdf_con_un_ticket_por_paquete_y_un_cupon_por_tramo(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    o = confeccion.recibida(cliente, url_admin_bd, e, t)
    r = cliente.get(f"/api/confeccion/ordenes/{o['id']}/tickets", headers=cabecera(t))
    assert (r.status_code, r.headers['content-type'], r.headers['content-disposition'], r.content[:5]) == (200, 'application/pdf', 'inline; filename="tickets_OSC-1.pdf"', b'%PDF-')
    texto = texto_pdf(r.content)
    assert [c for c in ('0001-001-01-5', '0001-001-02-3', '0001-002-01-3', '0001-003-01-1', 'PAQUETE 1 · 24 prendas') if c in texto] == [
        '0001-001-01-5', '0001-001-02-3', '0001-002-01-3', '0001-003-01-1', 'PAQUETE 1 · 24 prendas']


def test_sin_paquetes_recibidos_responde_409(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    o = confeccion.orden(cliente, url_admin_bd, e, t)
    r = cliente.get(f"/api/confeccion/ordenes/{o['id']}/tickets", headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'SIN_PAQUETES', 'mensaje': 'la orden aún no tiene paquetes recibidos: registre primero la guía del cliente'})


def test_sin_token_responde_401(cliente):
    r = cliente.get(f'/api/confeccion/ordenes/{uuid.uuid4()}/tickets')
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
