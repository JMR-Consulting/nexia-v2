import uuid

from tests.integration.utils import confeccion
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol

CAMBIO = {'nombre': 'Cerrar hombros con cinta', 'maquina': 'remalladora', 'minutos': '0.400', 'tarifa': '0.0600', 'activa': False}


def test_cambia_minutos_tarifa_y_estado_sin_tocar_el_codigo(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    o = confeccion.operacion(url_admin_bd, e, 'CER-HOM', 'Cerrar hombros')
    r = cliente.put(f'/api/confeccion/operaciones/{o}', headers=cabecera(token(cliente, e['admin'])), json=CAMBIO)
    assert (r.status_code, r.json()) == (200, {'id': o, 'codigo': 'CER-HOM', **CAMBIO})


def test_operacion_de_otra_empresa_responde_404_y_no_cambia(cliente, url_admin_bd):
    a = empresa(url_admin_bd)
    b = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, a)
    confeccion.activar(url_admin_bd, b)
    o = confeccion.operacion(url_admin_bd, b, 'CER-HOM', 'Cerrar hombros')
    r = cliente.put(f'/api/confeccion/operaciones/{o}', headers=cabecera(token(cliente, a['admin'])), json=CAMBIO)
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'operación inexistente'})
    assert ejecutar(url_admin_bd, 'SELECT nombre FROM conf_operacion WHERE id = %s', (o,)) == [('Cerrar hombros',)]


def test_sin_permiso_no_cambia(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    o = confeccion.operacion(url_admin_bd, e, 'CER-HOM', 'Cerrar hombros')
    r = cliente.put(f'/api/confeccion/operaciones/{o}', headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))), json=CAMBIO)
    assert (r.status_code, r.json()['codigo']) == (403, 'NX011')
    assert ejecutar(url_admin_bd, 'SELECT nombre FROM conf_operacion WHERE id = %s', (o,)) == [('Cerrar hombros',)]


def test_identificador_invalido_responde_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.put('/api/confeccion/operaciones/1;DROP', headers=cabecera(token(cliente, e['admin'])), json=CAMBIO)
    assert (r.status_code, r.json()['detalle'][0]['campo']) == (422, 'operacion_id')


def test_sin_token_responde_401(cliente):
    r = cliente.put(f'/api/confeccion/operaciones/{uuid.uuid4()}', json=CAMBIO)
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
