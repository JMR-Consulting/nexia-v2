import uuid

from tests.integration.utils import confeccion
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol


def test_reemplaza_la_ruta_y_las_tallas_del_modelo(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    a = confeccion.operacion(url_admin_bd, e, 'CER-HOM', 'Cerrar hombros', minutos='0.350', tarifa='0.0500')
    b = confeccion.operacion(url_admin_bd, e, 'PEG-CUE', 'Pegar cuello', minutos='0.600', tarifa='0.0900')
    m = confeccion.modelo(url_admin_bd, e, 'POLO-B01', [a])
    r = cliente.put(f'/api/confeccion/modelos/{m}', headers=cabecera(token(cliente, e['admin'])),
                    json={'nombre': 'Polo básico v2', 'tallas': ['M', 'L', 'XL'], 'ruta': [{'operacion_id': b}, {'operacion_id': a, 'tarifa': '0.0600'}]})
    x = r.json()
    assert r.status_code == 200
    assert (x['nombre'], x['tallas'], x['minutos'], x['tarifa'], [p['codigo'] for p in x['ruta']]) == ('Polo básico v2', ['M', 'L', 'XL'], '0.950', '0.1500', ['PEG-CUE', 'CER-HOM'])
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM conf_modelo_operacion WHERE modelo_id = %s', (m,)) == [(2,)]


def test_operacion_inactiva_no_entra_a_la_ruta_y_el_modelo_no_cambia(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    a = confeccion.operacion(url_admin_bd, e, 'CER-HOM', 'Cerrar hombros')
    b = confeccion.operacion(url_admin_bd, e, 'VIEJA', 'Operación vieja')
    ejecutar(url_admin_bd, 'UPDATE conf_operacion SET activa = false WHERE id = %s RETURNING id', (b,))
    m = confeccion.modelo(url_admin_bd, e, 'POLO-B01', [a])
    r = cliente.put(f'/api/confeccion/modelos/{m}', headers=cabecera(token(cliente, e['admin'])), json={'nombre': 'X', 'tallas': ['M'], 'ruta': [{'operacion_id': b}]})
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'la operación VIEJA está inactiva'})
    assert ejecutar(url_admin_bd, 'SELECT nombre FROM conf_modelo WHERE id = %s', (m,)) == [('Polo básico',)]


def test_sin_permiso_no_cambia(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    a = confeccion.operacion(url_admin_bd, e, 'CER-HOM', 'Cerrar hombros')
    m = confeccion.modelo(url_admin_bd, e, 'POLO-B01', [a])
    r = cliente.put(f'/api/confeccion/modelos/{m}', headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))),
                    json={'nombre': 'X', 'tallas': ['M'], 'ruta': [{'operacion_id': a}]})
    assert (r.status_code, r.json()['codigo']) == (403, 'NX011')
    assert ejecutar(url_admin_bd, 'SELECT nombre FROM conf_modelo WHERE id = %s', (m,)) == [('Polo básico',)]


def test_modelo_inexistente_responde_404(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    a = confeccion.operacion(url_admin_bd, e, 'CER-HOM', 'Cerrar hombros')
    r = cliente.put(f'/api/confeccion/modelos/{uuid.uuid4()}', headers=cabecera(token(cliente, e['admin'])), json={'nombre': 'X', 'tallas': ['M'], 'ruta': [{'operacion_id': a}]})
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'modelo inexistente'})


def test_sin_token_responde_401(cliente):
    r = cliente.put(f'/api/confeccion/modelos/{uuid.uuid4()}', json={})
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
