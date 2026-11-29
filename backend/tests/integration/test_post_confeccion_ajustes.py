from tests.integration.utils import confeccion
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol


def test_registra_adelanto_y_descuento_del_cliente(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    confeccion.operario(url_admin_bd, e, 1, 'Ana')
    t = token(cliente, e['admin'])
    r = cliente.post('/api/confeccion/ajustes', headers=cabecera(t), json={'ficha': 1, 'tipo': 'adelanto', 'fecha': '2026-11-18', 'importe': '50'})
    x = r.json()
    assert (r.status_code, x) == (201, {'id': x['id'], 'ficha': 1, 'nombre': 'Ana', 'tipo': 'adelanto', 'motivo': 'adelanto', 'fecha': '2026-11-18', 'importe': '50.00',
                                       'detalle': None, 'planilla': None})
    r = cliente.post('/api/confeccion/ajustes', headers=cabecera(t), json={'ficha': 1, 'tipo': 'descuento', 'motivo': 'cliente', 'fecha': '2026-11-19', 'importe': '3.60',
                                                                           'detalle': 'Auditoría PO-4512: 8 prendas de segunda'})
    assert (r.status_code, r.json()['motivo'], r.json()['importe']) == (201, 'cliente', '3.60')
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM conf_ajuste WHERE empresa_id = %s', (e['id'],)) == [(2,)]


def test_personal_a_jornal_o_ficha_inexistente_no_registra(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    confeccion.operario(url_admin_bd, e, 3, 'Rosa', pago='jornal')
    t = token(cliente, e['admin'])
    r = cliente.post('/api/confeccion/ajustes', headers=cabecera(t), json={'ficha': 3, 'tipo': 'adelanto', 'fecha': '2026-11-18', 'importe': '50'})
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'Rosa no trabaja a destajo: sus adelantos y descuentos van en la planilla general'})
    r = cliente.post('/api/confeccion/ajustes', headers=cabecera(t), json={'ficha': 9, 'tipo': 'adelanto', 'fecha': '2026-11-18', 'importe': '50'})
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'no hay operario con la ficha 9'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM conf_ajuste WHERE empresa_id = %s', (e['id'],)) == [(0,)]


def test_sin_permiso_no_registra(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    confeccion.operario(url_admin_bd, e, 1, 'Ana')
    r = cliente.post('/api/confeccion/ajustes', headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'jefe_taller'))),
                     json={'ficha': 1, 'tipo': 'adelanto', 'fecha': '2026-11-18', 'importe': '50'})
    assert (r.status_code, r.json()['codigo']) == (403, 'NX011')


def test_motivo_incoherente_o_importe_invalido_responde_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    r = cliente.post('/api/confeccion/ajustes', headers=cabecera(t), json={'ficha': 1, 'tipo': 'descuento', 'fecha': '2026-11-18', 'importe': '5'})
    assert (r.status_code, r.json()['detalle']) == (422, [{'campo': '', 'error': 'Value error, el descuento lleva motivo (cliente u otro); el adelanto no'}])
    r = cliente.post('/api/confeccion/ajustes', headers=cabecera(t), json={'ficha': 1, 'tipo': 'adelanto', 'fecha': '2026-11-18', 'importe': '-5', 'detalle': '<script>'})
    assert [x['campo'] for x in r.json()['detalle']] == ['importe']


def test_sin_token_responde_401(cliente):
    r = cliente.post('/api/confeccion/ajustes', json={})
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})


def test_el_adelanto_sale_por_tesoreria_a_nombre_del_operario(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    confeccion.operario(url_admin_bd, e, 1, 'Ana')
    t = token(cliente, e['admin'])
    cliente.post('/api/confeccion/ajustes', headers=cabecera(t), json={'ficha': 1, 'tipo': 'adelanto', 'fecha': '2026-11-18', 'importe': '50'})
    assert ejecutar(url_admin_bd, """SELECT x.serie || '-' || x.numero, d.clase, d.comprobante, d.total::text, t.tipo_documento, t.numero_documento, t.es_trabajador
                                     FROM tes_documento d JOIN documento x ON x.id = d.documento_id JOIN tercero t ON t.id = d.tercero_id
                                     JOIN conf_ajuste j ON j.documento_id = d.documento_id WHERE d.empresa_id = %s""", (e['id'],)) == [
        ('ADC-1', 'destajo', 'ADC-1', '50.00', '1', '40000001', True)]


def test_adelanto_a_operario_sin_dni_no_se_registra(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    ejecutar(url_admin_bd, "INSERT INTO conf_operario (empresa_id, ficha, codigo, nombre, pago) VALUES (%s, 1, 'O1', 'Ana', 'destajo') RETURNING id", (e['id'],))
    r = cliente.post('/api/confeccion/ajustes', headers=cabecera(token(cliente, e['admin'])), json={'ficha': 1, 'tipo': 'adelanto', 'fecha': '2026-11-18', 'importe': '50'})
    assert (r.status_code, r.json()) == (409, {'codigo': 'SIN_DOCUMENTO', 'mensaje': 'registre el DNI de Ana (ficha 1): se paga y se contabiliza a su nombre'})
    assert ejecutar(url_admin_bd, 'SELECT (SELECT count(*) FROM conf_ajuste WHERE empresa_id = %s), (SELECT count(*) FROM tes_documento WHERE empresa_id = %s)',
                    (e['id'], e['id'])) == [(0, 0)]
