import threading

from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol

CUADRADO = {'fecha': '2026-11-10', 'glosa': 'Aporte de capital', 'lineas': [{'cuenta': '104101', 'cargo': '5000.00'}, {'cuenta': '501101', 'abono': '5000.00'}]}


def test_registra_contabiliza_y_confirma_su_documento(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.post('/api/contabilidad/asientos', headers=cabecera(token(cliente, e['admin'])), json=CUADRADO)
    cuerpo = r.json()
    assert r.status_code == 201
    assert cuerpo == {'id': cuerpo['id'], 'fecha': '2026-11-10', 'periodo': '2026-11', 'origen': 'manual', 'estado': 'contabilizado', 'glosa': 'Aporte de capital',
                      'serie': 'MAN', 'numero': 1, 'extorna_asiento_id': None, 'total': '5000.00',
                      'lineas': [{'orden': 1, 'cuenta': '104101', 'nombre': 'Cuentas corrientes operativas - MN', 'cargo': '5000.00', 'abono': '0.00', 'moneda': 'PEN',
                                  'importe_me': None, 'tipo_cambio': None, 'anexo_tipo': None, 'anexo_id': None, 'anexo': None, 'centro_costo': None},
                                 {'orden': 2, 'cuenta': '501101', 'nombre': 'Capital social - acciones', 'cargo': '0.00', 'abono': '5000.00', 'moneda': 'PEN',
                                  'importe_me': None, 'tipo_cambio': None, 'anexo_tipo': None, 'anexo_id': None, 'anexo': None, 'centro_costo': None}]}
    assert ejecutar(url_admin_bd, """SELECT d.estado, d.serie, d.numero FROM asiento a JOIN documento d ON d.id = a.documento_id WHERE a.id = %s""", (cuerpo['id'],)) == [('confirmado', 'MAN', 1)]



def test_la_linea_economica_nace_de_la_operacion_fuente_de_contabilidad(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.post('/api/contabilidad/asientos', headers=cabecera(token(cliente, e['admin'])), json=CUADRADO)
    assert r.status_code == 201
    assert ejecutar(url_admin_bd, """SELECT f.modulo, f.tipo, f.referencia = d.id::text, u.correo, l.fuente_tipo, l.fuente_id = f.id, l.valorizacion, l.importe::text
                                     FROM asiento a JOIN documento d ON d.id = a.documento_id
                                     JOIN operacion_fuente f ON f.documento_id = d.id JOIN usuario u ON u.id = f.registrado_por
                                     JOIN documento_linea l ON l.documento_id = d.id
                                     WHERE a.id = %s""", (r.json()['id'],)) == [('contabilidad', 'asiento_manual', True, e['admin'], 'contabilidad.asiento_manual', True, 'declarada', '5000.00')]

def test_descuadrado_responde_409_y_no_deja_rastro(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.post('/api/contabilidad/asientos', headers=cabecera(token(cliente, e['admin'])),
                     json={**CUADRADO, 'lineas': [{'cuenta': '104101', 'cargo': '5000.00'}, {'cuenta': '501101', 'abono': '4999.99'}]})
    assert r.status_code == 409
    assert r.json() == {'codigo': 'NX103', 'mensaje': 'asiento descuadrado: cargo 5000.00 abono 4999.99 (212)'}
    assert ejecutar(url_admin_bd, 'SELECT (SELECT count(*) FROM asiento WHERE empresa_id = %s), (SELECT count(*) FROM documento WHERE empresa_id = %s)', (e['id'], e['id'])) == [(0, 0)]


def test_cuenta_agrupadora_no_recibe_movimiento(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.post('/api/contabilidad/asientos', headers=cabecera(token(cliente, e['admin'])),
                     json={**CUADRADO, 'lineas': [{'cuenta': '104101', 'cargo': '10.00'}, {'cuenta': '501100', 'abono': '10.00'}]})
    assert r.status_code == 404
    assert r.json() == {'codigo': 'NX115', 'mensaje': 'cuenta 501100 inexistente'}


def test_cuenta_que_pide_anexo_sin_anexo_responde_409(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.post('/api/contabilidad/asientos', headers=cabecera(token(cliente, e['admin'])),
                     json={**CUADRADO, 'lineas': [{'cuenta': '121201', 'cargo': '10.00'}, {'cuenta': '702111', 'abono': '10.00'}]})
    assert r.status_code == 409
    assert r.json()['codigo'] == 'NX105'


def test_periodo_cerrado_responde_409(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    cliente.post('/api/contabilidad/periodos/2026-10/cierre', headers=cabecera(t))
    r = cliente.post('/api/contabilidad/asientos', headers=cabecera(t), json={**CUADRADO, 'fecha': '2026-10-31'})
    assert r.status_code == 409
    assert r.json() == {'codigo': 'NX101', 'mensaje': 'periodo 2026-10 no abierto (cerrado)'}


def test_usuario_sin_permiso_de_registro_responde_403(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    c = usuario_con_rol(url_admin_bd, e['id'], 'consulta')
    r = cliente.post('/api/contabilidad/asientos', headers=cabecera(token(cliente, c)), json=CUADRADO)
    assert r.status_code == 403
    assert r.json() == {'codigo': 'NX011', 'mensaje': 'registrar un asiento manual exige el permiso contabilidad.asiento.registrar'}
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM asiento WHERE empresa_id = %s', (e['id'],)) == [(0,)]


def test_contabilidad_suspendida_no_admite_asientos(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    ejecutar(url_admin_bd, "UPDATE modulo_empresa SET estado = 'suspendido' WHERE empresa_id = %s AND modulo = 'contabilidad'", (e['id'],))
    r = cliente.post('/api/contabilidad/asientos', headers=cabecera(token(cliente, e['admin'])), json=CUADRADO)
    assert r.status_code == 409
    assert r.json() == {'codigo': 'NX130', 'mensaje': 'Contabilidad no está habilitada para la empresa (278)'}


def test_clave_de_idempotencia_repetida_devuelve_el_mismo_asiento(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    h = {**cabecera(t), 'Idempotency-Key': 'aporte-001'}
    r1 = cliente.post('/api/contabilidad/asientos', headers=h, json=CUADRADO)
    r2 = cliente.post('/api/contabilidad/asientos', headers=h, json=CUADRADO)
    assert (r1.status_code, r2.status_code) == (201, 409)
    assert r2.json()['codigo'] == 'NX042'
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM asiento WHERE empresa_id = %s', (e['id'],)) == [(1,)]


def test_linea_con_cargo_y_abono_responde_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.post('/api/contabilidad/asientos', headers=cabecera(token(cliente, e['admin'])),
                     json={**CUADRADO, 'lineas': [{'cuenta': '104101', 'cargo': '1.00', 'abono': '1.00'}, {'cuenta': '501101', 'abono': '1.00'}]})
    assert r.status_code == 422
    assert r.json() == {'codigo': 'DATOS', 'mensaje': 'datos inválidos', 'detalle': [{'campo': 'lineas.0', 'error': 'Value error, cada línea lleva cargo o abono, no ambos ni ninguno'}]}


def test_una_sola_linea_responde_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.post('/api/contabilidad/asientos', headers=cabecera(token(cliente, e['admin'])), json={**CUADRADO, 'lineas': [{'cuenta': '104101', 'cargo': '1.00'}]})
    assert r.status_code == 422
    assert r.json() == {'codigo': 'DATOS', 'mensaje': 'datos inválidos', 'detalle': [{'campo': 'lineas', 'error': 'List should have at least 2 items after validation, not 1'}]}


def test_importe_con_tres_decimales_responde_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.post('/api/contabilidad/asientos', headers=cabecera(token(cliente, e['admin'])),
                     json={**CUADRADO, 'lineas': [{'cuenta': '104101', 'cargo': '1.001'}, {'cuenta': '501101', 'abono': '1.001'}]})
    assert r.status_code == 422
    assert r.json()['detalle'][0] == {'campo': 'lineas.0.cargo', 'error': 'Decimal input should have no more than 2 decimal places'}


def test_dos_registros_simultaneos_numeran_sin_duplicar(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    estados = []
    hilos = [threading.Thread(target=lambda: estados.append(cliente.post('/api/contabilidad/asientos', headers=cabecera(t), json=CUADRADO).status_code)) for _ in range(4)]
    [h.start() for h in hilos]
    [h.join() for h in hilos]
    assert estados == [201, 201, 201, 201]
    assert ejecutar(url_admin_bd, "SELECT array_agg(numero ORDER BY numero) FROM documento WHERE empresa_id = %s", (e['id'],)) == [([1, 2, 3, 4],)]
