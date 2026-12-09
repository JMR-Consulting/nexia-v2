import uuid

from tests.integration.utils import planillas
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol


def _ficha(cliente, t, i, **cambios):
    return cliente.put(f'/api/planillas/trabajadores/{i}/ficha', headers=cabecera(t), json={**planillas.FICHA, **cambios})


def test_guarda_y_reemplaza_la_ficha_del_t_registro(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    planillas.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    planillas.contrato(url_admin_bd, e, '41234567', 'Ana Torres', '3000.00')
    i = planillas.trabajador_id(url_admin_bd, e, '41234567')
    r = _ficha(cliente, t, i, sctr_salud='1', sctr_pension='1')
    assert (r.status_code, r.json()) == (200, {'apellido_paterno': 'Torres', 'apellido_materno': 'Vega', 'nombres': 'Ana María', 'nacimiento': '1990-05-14', 'sexo': '2',
        'nacionalidad': None, 'pais_emisor': None, 'celular': '987654321', 'correo': 'ana.torres@correo.pe', 'via_tipo': '2', 'via_nombre': 'Los Pinos',
        'via_numero': '123', 'departamento': None, 'interior': None, 'manzana': None, 'lote': None, 'kilometro': None, 'block': None, 'etapa': None,
        'zona_tipo': '1', 'zona_nombre': 'Santa Rosa', 'referencia': None, 'ubigeo': '140108', 'situacion_educativa': '07', 'ocupacion': '771003',
        'discapacidad': False, 'sindicalizado': False, 'jornada_atipica': False, 'jornada_maxima': True, 'nocturno': False, 'categoria_ocupacional': '02',
        'situacion_especial': '0', 'tipo_pago': '2', 'sctr_salud': '1', 'sctr_pension': '1', 'eps': None})
    r = _ficha(cliente, t, i, celular='912345678', via_numero=None, manzana='B', lote='7')
    assert (r.status_code, r.json()['celular'], r.json()['via_numero'], r.json()['manzana'], r.json()['sctr_salud']) == (200, '912345678', None, 'B', None)
    assert ejecutar(url_admin_bd, 'SELECT count(*), max(celular), max(lote) FROM pla_ficha WHERE empresa_id = %s', (e['id'],)) == [(1, '912345678', '7')]


def test_extranjero_con_nacionalidad_y_pasaporte_con_pais_emisor(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    planillas.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    i = ejecutar(url_admin_bd, """INSERT INTO tercero (empresa_id, tipo_documento, numero_documento, nombre, es_trabajador) VALUES (%s, '7', 'AB1234567', 'John Smith', true)
                                  RETURNING id::text""", (e['id'],))[0][0]
    r = _ficha(cliente, t, i)
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'con carné de extranjería o pasaporte va la nacionalidad (tabla 4)'})
    r = _ficha(cliente, t, i, nacionalidad='9245')
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'con pasaporte va el país emisor del documento (tabla 26)'})
    r = _ficha(cliente, t, i, nacionalidad='9245', pais_emisor='USA')
    assert (r.status_code, r.json()['nacionalidad'], r.json()['pais_emisor']) == (200, '9245', 'USA')


def test_datos_invalidos_422_trabajador_inexistente_o_de_otra_empresa_404(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    planillas.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    planillas.contrato(url_admin_bd, e, '41234567', 'Ana Torres', '3000.00')
    i = planillas.trabajador_id(url_admin_bd, e, '41234567')
    for cambio in ({'sexo': 'F'}, {'celular': '12345'}, {'correo': 'sin-arroba'}, {'ubigeo': '1401'}, {'nacimiento': '2099-01-01'}, {'zona_tipo': None},
                   {'categoria_ocupacional': '05'}, {'via_nombre': 'Avenida de los Próceres de la Independencia'}, {'apellido_paterno': ''},
                   {'via_numero': "1'; DROP TABLE pla_ficha;--"}, {'manzana': '<b>'}, {'clave': 'x'}):
        assert (_ficha(cliente, t, i, **cambio).status_code, cambio) == (422, cambio)
    otra = empresa(url_admin_bd)
    planillas.activar(url_admin_bd, otra)
    for x in (i, str(uuid.uuid4())):
        r = _ficha(cliente, token(cliente, otra['admin']), x)
        assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'trabajador inexistente'})
    assert cliente.put('/api/planillas/trabajadores/abc/ficha', headers=cabecera(t), json=planillas.FICHA).status_code == 422
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM pla_ficha WHERE trabajador_id = %s', (i,)) == [(0,)]


def test_sin_permiso_403_sin_modulo_403_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    planillas.activar(url_admin_bd, e)
    planillas.contrato(url_admin_bd, e, '41234567', 'Ana Torres', '3000.00')
    i = planillas.trabajador_id(url_admin_bd, e, '41234567')
    assert _ficha(cliente, token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta')), i).status_code == 403
    otra = empresa(url_admin_bd)
    r = _ficha(cliente, token(cliente, otra['admin']), i)
    assert (r.status_code, r.json()) == (403, {'codigo': 'MODULO', 'mensaje': 'la empresa no tiene contratado el módulo Planillas'})
    assert cliente.put(f'/api/planillas/trabajadores/{i}/ficha', json=planillas.FICHA).status_code == 401
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM pla_ficha WHERE trabajador_id = %s', (i,)) == [(0,)]


def test_trabajo_nocturno_exige_la_rmv_mas_35_por_ciento_proporcional_a_la_jornada(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    planillas.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    planillas.contrato(url_admin_bd, e, '41234567', 'Ana Torres', '1600.00')
    i = planillas.trabajador_id(url_admin_bd, e, '41234567')
    r = _ficha(cliente, t, i, nocturno=True)
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'el trabajador nocturno no puede ganar menos que la RMV más 35 %: S/ 1,660.50 al mes por su jornada '
                                                                            '(D. S. 007-2002-TR, art. 8); su contrato tiene S/ 1,600.00'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM pla_ficha WHERE trabajador_id = %s', (i,)) == [(0,)]
    ejecutar(url_admin_bd, "UPDATE pla_contrato SET horas_semana = 24 WHERE trabajador_id = %s RETURNING id", (i,))
    r = _ficha(cliente, t, i, nocturno=True)
    assert (r.status_code, r.json()['nocturno']) == (200, True)
    planillas.contrato(url_admin_bd, e, '42345678', 'Luis Paz', '0.00', pago='destajo')
    r = _ficha(cliente, t, planillas.trabajador_id(url_admin_bd, e, '42345678'), nocturno=True)
    assert r.status_code == 200
