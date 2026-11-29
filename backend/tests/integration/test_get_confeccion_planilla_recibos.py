import uuid

from tests.integration.utils import confeccion
from tests.integration.utils.datos import cabecera, empresa, token

RUC = '10400000011'


def test_lista_los_honorarios_sin_recibo_y_quita_los_registrados(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    p = confeccion.destajo_cerrado(cliente, url_admin_bd, e, t, 'honorarios', RUC)
    r = cliente.get(f"/api/confeccion/planillas/{p['id']}/recibos", headers=cabecera(t))
    assert (r.status_code, r.json()) == (200, [{'ficha': 1, 'nombre': 'Ana', 'servicio': '14.70'}])
    cliente.post(f"/api/confeccion/planillas/{p['id']}/recibos", headers=cabecera(t), json={'ficha': 1, 'serie': 'E001', 'numero': 15, 'fecha': '2026-11-22'})
    assert cliente.get(f"/api/confeccion/planillas/{p['id']}/recibos", headers=cabecera(t)).json() == []


def test_planilla_de_operarios_en_planilla_no_tiene_recibos_pendientes(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    p = confeccion.destajo_cerrado(cliente, url_admin_bd, e, t)
    assert cliente.get(f"/api/confeccion/planillas/{p['id']}/recibos", headers=cabecera(t)).json() == []


def test_planilla_inexistente_responde_404(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    r = cliente.get(f'/api/confeccion/planillas/{uuid.uuid4()}/recibos', headers=cabecera(token(cliente, e['admin'])))
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'planilla inexistente'})


def test_sin_token_responde_401(cliente):
    r = cliente.get(f'/api/confeccion/planillas/{uuid.uuid4()}/recibos')
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
