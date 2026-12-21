import uuid

from tests.integration.utils import confeccion
from tests.integration.utils.archivos import texto_pdf
from tests.integration.utils.datos import cabecera, empresa, token


def test_pdf_con_la_boleta_de_cada_costurero(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    confeccion.con_cupones(cliente, url_admin_bd, e, t)
    confeccion.con_planillas(url_admin_bd, e)
    p = cliente.post('/api/confeccion/planillas', headers=cabecera(t), json={'desde': '2026-11-16', 'hasta': '2026-11-21'}).json()
    r = cliente.get(f"/api/confeccion/planillas/{p['id']}/boletas", headers=cabecera(t))
    assert (r.status_code, r.headers['content-type'], r.headers['content-disposition']) == (200, 'application/pdf', 'inline; filename="boletas_PLD-1.pdf"')
    texto = texto_pdf(r.content)
    assert [x for x in ('Ficha 1 · Ana', 'Destajo por cupones', 'S/ 14.70', 'Neto a pagar', 'Recibí conforme', f"RUC {e['ruc']}") if x not in texto] == []


def test_planilla_inexistente_responde_404(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    r = cliente.get(f'/api/confeccion/planillas/{uuid.uuid4()}/boletas', headers=cabecera(token(cliente, e['admin'])))
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'planilla inexistente'})


def test_sin_token_responde_401(cliente):
    r = cliente.get(f'/api/confeccion/planillas/{uuid.uuid4()}/boletas')
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
