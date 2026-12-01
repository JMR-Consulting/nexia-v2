from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol

LINEAS = [{'lado': 'cargo', 'hecho': 'dato', 'regla_cuenta': 'fija', 'cuenta_fija': '636101', 'regla_importe': 'dato', 'dato': 'base',
           'regla_centro_costo': 'fijo', 'centro_costo_codigo': 'PRO'},
          {'lado': 'abono', 'hecho': 'dato', 'regla_cuenta': 'fija', 'cuenta_fija': '421201', 'regla_importe': 'dato', 'dato': 'base'}]
VACIO = {'filtro_tipo': None, 'filtro_naturaleza': None, 'filtro_fuente': None, 'filtro_signo': None, 'filtro_entre_clases': None,
         'regla_centro_costo': None, 'centro_costo_codigo': None}


def test_crea_y_publica_la_plantilla(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.post('/api/contabilidad/plantillas', headers=cabecera(token(cliente, e['admin'])),
                     json={'tipo_evento': 'contabilidad.energia', 'vigente_desde': '2026-11-01', 'lineas': LINEAS})
    cuerpo = r.json()
    assert r.status_code == 201
    assert cuerpo == {'id': cuerpo['id'], 'tipo_evento': 'contabilidad.energia', 'version': 1, 'vigente_desde': '2026-11-01', 'publicada': True,
                      'datos': ['base'], 'n_lineas': 2,
                      'lineas': [{**VACIO, **LINEAS[0], 'orden': 1}, {**VACIO, **LINEAS[1], 'orden': 2}]}
    assert ejecutar(url_admin_bd, """SELECT p.tipo_evento, v.publicada, count(l.*) FROM plantilla_version v JOIN plantilla_asiento p ON p.id = v.plantilla_id
                                     JOIN plantilla_linea l ON l.plantilla_version_id = v.id WHERE v.id = %s GROUP BY 1, 2""",
                    (cuerpo['id'],)) == [('contabilidad.energia', True, 2)]


def test_tipo_de_evento_que_ya_tiene_plantilla_responde_409(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.post('/api/contabilidad/plantillas', headers=cabecera(token(cliente, e['admin'])),
                     json={'tipo_evento': 'contabilidad.servicio_por_pagar', 'vigente_desde': '2026-11-01', 'lineas': LINEAS})
    assert r.status_code == 409
    assert r.json() == {'codigo': 'EXISTE', 'mensaje': 'ya hay una plantilla para ese tipo de evento'}
    assert ejecutar(url_admin_bd, "SELECT count(*) FROM plantilla_asiento WHERE empresa_id = %s", (e["id"],)) == [(31,)]


def test_sin_permiso_de_plantillas_responde_403_y_no_crea_nada(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    c = usuario_con_rol(url_admin_bd, e['id'], 'contador')
    r = cliente.post('/api/contabilidad/plantillas', headers=cabecera(token(cliente, c)),
                     json={'tipo_evento': 'contabilidad.energia', 'vigente_desde': '2026-11-01', 'lineas': LINEAS})
    assert r.status_code == 403
    assert r.json() == {'codigo': 'NX011', 'mensaje': 'cambiar plantilla_asiento exige el permiso contabilidad.plantilla.administrar (367)'}
    assert ejecutar(url_admin_bd, "SELECT count(*) FROM plantilla_asiento WHERE empresa_id = %s", (e["id"],)) == [(31,)]


def test_regla_que_el_dsl_cerrado_no_admite_responde_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    malas = [{**LINEAS[1], 'regla_importe': 'gastos'}, LINEAS[0]]                       # gastos es un cálculo, no un dato
    r = cliente.post('/api/contabilidad/plantillas', headers=cabecera(token(cliente, e['admin'])),
                     json={'tipo_evento': 'contabilidad.energia', 'vigente_desde': '2026-11-01', 'lineas': malas})
    assert r.status_code == 422
    assert r.json()['codigo'] == 'DATOS' and r.json()['mensaje'].startswith('datos inválidos para la base: new row for relation "plantilla_linea" violates check constraint')
    assert ejecutar(url_admin_bd, "SELECT count(*) FROM plantilla_asiento WHERE empresa_id = %s", (e["id"],)) == [(31,)]


def test_datos_invalidos_responden_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    casos = [{'tipo_evento': 'venta.reconocida', 'vigente_desde': '2026-11-01', 'lineas': LINEAS},                       # evento de otro módulo
             {'tipo_evento': 'contabilidad.energia', 'vigente_desde': '2026-11-01', 'lineas': LINEAS[:1]},              # una sola línea
             {'tipo_evento': 'contabilidad.energia', 'vigente_desde': '2026-11-01', 'lineas': [{**LINEAS[0], 'cuenta_fija': None}, LINEAS[1]]},
             {'tipo_evento': 'contabilidad.energia', 'vigente_desde': '2026-11-01', 'lineas': LINEAS, 'extra': 1},
             {'tipo_evento': 'contabilidad.energia', 'vigente_desde': '2026-11-01', 'lineas': [{**LINEAS[0], 'regla_importe': 'importe * 2'}, LINEAS[1]]}]
    campos = []
    for c in casos:
        r = cliente.post('/api/contabilidad/plantillas', headers=cabecera(t), json=c)
        assert r.status_code == 422 and r.json()['codigo'] == 'DATOS', r.text
        campos.append([d['campo'] for d in r.json()['detalle']])
    assert campos == [['tipo_evento'], ['lineas'], ['lineas.0'], ['extra'], ['lineas.0.regla_importe']]
    assert ejecutar(url_admin_bd, "SELECT count(*) FROM plantilla_asiento WHERE empresa_id = %s", (e["id"],)) == [(31,)]


def test_sin_token_responde_401(cliente):
    r = cliente.post('/api/contabilidad/plantillas', json={'tipo_evento': 'contabilidad.energia', 'vigente_desde': '2026-11-01', 'lineas': LINEAS})
    assert r.status_code == 401
    assert r.json() == {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'}
