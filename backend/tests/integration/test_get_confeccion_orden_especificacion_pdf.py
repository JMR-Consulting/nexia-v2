import io
import uuid

import pdfplumber

from tests.integration.utils import confeccion
from tests.integration.utils.datos import cabecera, empresa, token


def test_hoja_de_especificaciones_en_pdf(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    o = confeccion.orden(cliente, url_admin_bd, e, t)
    r = cliente.get(f"/api/confeccion/ordenes/{o['id']}/especificacion/pdf", headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'SIN_ESPECIFICACION', 'mensaje': 'la orden OSC-1 no tiene hoja de especificaciones'})
    cliente.put(f"/api/confeccion/ordenes/{o['id']}/especificacion", headers=cabecera(t), json={'oc_numero': 'OC-4471', 'oc_fecha': '2026-11-20',
        'costura': 'Remalle 4 hilos.', 'medidas': [{'punto': 'Largo total', 'tolerancia': '1', 'valores': {'S': '68', 'M': '70'}}]})
    r = cliente.get(f"/api/confeccion/ordenes/{o['id']}/especificacion/pdf", headers=cabecera(t))
    with pdfplumber.open(io.BytesIO(r.content)) as pdf:
        texto = pdf.pages[0].extract_text()
    assert (r.status_code, r.headers['content-type'], ['OC OC-4471 · del 2026-11-20' in texto, 'Largo total 68.0 70.0 - 1.0' in texto,
                                                       'Remalle 4 hilos.' in texto]) == (200, 'application/pdf', [True, True, True])


def test_orden_inexistente_404_y_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    r = cliente.get(f'/api/confeccion/ordenes/{uuid.uuid4()}/especificacion/pdf', headers=cabecera(token(cliente, e['admin'])))
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'orden de servicio inexistente'})
    r = cliente.get(f'/api/confeccion/ordenes/{uuid.uuid4()}/especificacion/pdf')
    assert r.status_code == 401
