from tests.integration.utils import confeccion
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol


def test_muestra_lo_pendiente_sin_cerrar_nada(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    confeccion.con_cupones(cliente, url_admin_bd, e, t)
    r = cliente.get('/api/confeccion/planillas/previa', params={'desde': '2026-11-16', 'hasta': '2026-11-21'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (200, {'desde': '2026-11-16', 'hasta': '2026-11-21', 'total': '14.70', 'modulos': [], 'lineas': [
        {'ficha': 1, 'codigo': 'O1', 'nombre': 'Ana', 'dni': '40000001', 'horas': '0.00', 'cupones': 2, 'prendas': 49, 'minutos': '98.000', 'destajo': '14.70', 'parte_modulo': '0.00',
         'descuento_defectos': '0.00', 'descuentos': '0.00', 'adelantos': '0.00', 'neto': '14.70', 'eficiencia': None}]})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM conf_avance WHERE empresa_id = %s AND planilla_id IS NOT NULL', (e['id'],)) == [(0,)]
    assert cliente.get('/api/confeccion/planillas/previa', params={'desde': '2026-11-01', 'hasta': '2026-11-15'}, headers=cabecera(t)).json()['lineas'] == []


def test_sin_permiso_o_fechas_invalidas(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    r = cliente.get('/api/confeccion/planillas/previa', params={'desde': '2026-11-16', 'hasta': '2026-11-21'}, headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'digitador'))))
    assert (r.status_code, r.json()['codigo']) == (403, 'NX011')
    r = cliente.get('/api/confeccion/planillas/previa', params={'desde': '2026-11-21', 'hasta': '2026-11-01'}, headers=cabecera(token(cliente, e['admin'])))
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'la planilla va de una fecha a otra igual o posterior, de hasta 31 días'})


def test_sin_token_responde_401(cliente):
    r = cliente.get('/api/confeccion/planillas/previa', params={'desde': '2026-11-16', 'hasta': '2026-11-21'})
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
