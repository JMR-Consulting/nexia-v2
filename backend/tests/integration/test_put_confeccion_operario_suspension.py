import uuid

from tests.integration.utils import confeccion
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol


def test_registra_y_corrige_la_constancia_del_anio(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    o = confeccion.operario(url_admin_bd, e, 1, 'Ana', modalidad='honorarios', ruc='10400000011')
    cliente.put(f'/api/confeccion/operarios/{o}/suspension', headers=cabecera(t), json={'anio': 2026, 'constancia': '1111'})
    r = cliente.put(f'/api/confeccion/operarios/{o}/suspension', headers=cabecera(t), json={'anio': 2026, 'constancia': '2026001234'})
    assert (r.status_code, r.json()) == (200, {'id': o, 'ficha': 1, 'codigo': 'O1', 'nombre': 'Ana', 'dni': '40000001', 'pago': 'destajo', 'jornal': None,
                                               'modalidad': 'honorarios', 'ruc': '10400000011', 'linea': None, 'activo': True,
                                               'suspensiones': [{'anio': 2026, 'constancia': '2026001234'}]})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM conf_suspension_cuarta WHERE empresa_id = %s', (e['id'],)) == [(1,)]


def test_operario_sin_honorarios_responde_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    o = confeccion.operario(url_admin_bd, e, 1, 'Ana')
    r = cliente.put(f'/api/confeccion/operarios/{o}/suspension', headers=cabecera(token(cliente, e['admin'])), json={'anio': 2026, 'constancia': '1'})
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'Ana no emite recibos por honorarios'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM conf_suspension_cuarta WHERE empresa_id = %s', (e['id'],)) == [(0,)]


def test_operario_de_otra_empresa_responde_404(cliente, url_admin_bd):
    a = empresa(url_admin_bd)
    b = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, a)
    confeccion.activar(url_admin_bd, b)
    o = confeccion.operario(url_admin_bd, b, 1, 'Ana', modalidad='honorarios', ruc='10400000011')
    r = cliente.put(f'/api/confeccion/operarios/{o}/suspension', headers=cabecera(token(cliente, a['admin'])), json={'anio': 2026, 'constancia': '1'})
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'operario inexistente'})


def test_sin_permiso_de_planilla_responde_403(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    o = confeccion.operario(url_admin_bd, e, 1, 'Ana', modalidad='honorarios', ruc='10400000011')
    r = cliente.put(f'/api/confeccion/operarios/{o}/suspension', headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'digitador'))),
                    json={'anio': 2026, 'constancia': '1'})
    assert (r.status_code, r.json()) == (403, {'codigo': 'NX011', 'mensaje': 'se requiere el permiso confeccion.planilla.cerrar (367)'})


def test_datos_invalidos_responden_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.put(f'/api/confeccion/operarios/{uuid.uuid4()}/suspension', headers=cabecera(token(cliente, e['admin'])),
                    json={'anio': 1999, 'constancia': 'A-12', 'x': 1})
    assert [x['campo'] for x in r.json()['detalle']] == ['anio', 'constancia', 'x']


def test_sin_token_responde_401(cliente):
    r = cliente.put(f'/api/confeccion/operarios/{uuid.uuid4()}/suspension', json={})
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
