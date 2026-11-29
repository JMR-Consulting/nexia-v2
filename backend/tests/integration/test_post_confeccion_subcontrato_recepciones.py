import uuid

from tests.integration.utils import compras, confeccion
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token

RUC = '20512345671'


def _enviado(cliente, url, e, t, cantidad=600):
    o = confeccion.orden(cliente, url, e, t)
    compras.maestros(url, e, RUC)
    s = cliente.post(f"/api/confeccion/ordenes/{o['id']}/subcontratos", headers=cabecera(t), json={'ruc': RUC, 'servicio': 'Bordado de logo', 'precio': '0.3500'}).json()
    sid = s['subcontratos'][0]['id']
    cliente.post(f'/api/confeccion/subcontratos/{sid}/envios', headers=cabecera(t), json={'fecha': '2026-11-29', 'cantidad': cantidad})
    return sid


def test_recibe_buenas_y_defectuosas_y_valoriza_lo_recibido(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    sid = _enviado(cliente, url_admin_bd, e, t)
    r = cliente.post(f'/api/confeccion/subcontratos/{sid}/recepciones', headers=cabecera(t), json={'fecha': '2026-12-02', 'buenas': 580, 'defectuosas': 10, 'guia': 'EG01-88'})
    x = r.json()
    assert (r.status_code, {k: x['subcontratos'][0][k] for k in ('recibidas', 'defectuosas', 'en_taller', 'valor_recibido')}, x['talleres'][0]['por_facturar'],
            x['talleres'][0]['alertas']) == (201, {'recibidas': 580, 'defectuosas': 10, 'en_taller': 10, 'valor_recibido': '203.00'}, '203.00',
                                             ['tiene 10 prendas de la orden en su poder'])
    assert ejecutar(url_admin_bd, "SELECT buenas, defectuosas FROM conf_subcontrato_movimiento WHERE empresa_id = %s AND tipo = 'recepcion'", (e['id'],)) == [(580, 10)]


def test_no_recibe_mas_de_lo_que_el_taller_tiene_ni_una_recepcion_vacia(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    sid = _enviado(cliente, url_admin_bd, e, t, 100)
    r = cliente.post(f'/api/confeccion/subcontratos/{sid}/recepciones', headers=cabecera(t), json={'fecha': '2026-12-02', 'buenas': 95, 'defectuosas': 6})
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'Proveedor S.A.C. tiene 100 prendas de la orden en su poder'})
    r = cliente.post(f'/api/confeccion/subcontratos/{sid}/recepciones', headers=cabecera(t), json={'fecha': '2026-12-02', 'buenas': 0})
    assert (r.status_code, r.json()['detalle']) == (422, [{'campo': '', 'error': 'Value error, la recepción lleva al menos una prenda'}])
    assert ejecutar(url_admin_bd, "SELECT count(*) FROM conf_subcontrato_movimiento WHERE empresa_id = %s AND tipo = 'recepcion'", (e['id'],)) == [(0,)]


def test_datos_invalidos_responden_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.post(f'/api/confeccion/subcontratos/{uuid.uuid4()}/recepciones', headers=cabecera(token(cliente, e['admin'])),
                     json={'fecha': '2026-12-02', 'buenas': -1, 'defectuosas': -1, 'x': 1})
    assert [x['campo'] for x in r.json()['detalle']] == ['buenas', 'defectuosas', 'x']


def test_sin_token_responde_401(cliente):
    r = cliente.post(f'/api/confeccion/subcontratos/{uuid.uuid4()}/recepciones', json={})
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
