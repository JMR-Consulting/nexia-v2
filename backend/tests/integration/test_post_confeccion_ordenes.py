from tests.integration.utils import confeccion
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol


def _orden(m, c, **extra):
    return {'cliente_id': c, 'modelo_id': m, 'referencia': 'PO-4512', 'precio': '1.3000', 'fecha_recepcion': '2026-11-28', 'fecha_entrega': '2026-12-12',
            'lineas': [{'color': 'negro', 'talla': 's', 'cantidad': 300}, {'color': 'Negro', 'talla': 'M', 'cantidad': 500}, {'color': 'BLANCO', 'talla': 'L', 'cantidad': 200}], **extra}


def test_registra_la_orden_con_su_matriz_cotizacion_y_objeto_de_costo(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    confeccion.parametros(url_admin_bd, e)
    m, c = confeccion.polo(url_admin_bd, e), confeccion.cliente(url_admin_bd, e)
    r = cliente.post('/api/confeccion/ordenes', headers=cabecera(token(cliente, e['admin'])), json=_orden(m, c))
    o = r.json()
    assert r.status_code == 201
    assert {k: v for k, v in o.items() if k not in ('id', 'objeto_costo_id', 'cotizacion', 'dias_para_entrega')} == {
        'registro': 'OSC-1', 'estado': 'registrada', 'sistema': 'linea', 'cliente_id': c, 'cliente': 'Exportadora S.A.C.', 'modelo_id': m, 'modelo': 'POLO-B01', 'modelo_nombre': 'Polo básico',
        'referencia': 'PO-4512', 'precio': '1.3000', 'fecha_recepcion': '2026-11-28', 'fecha_entrega': '2026-12-12', 'prendas': 1000, 'minutos_prenda': '3.200',
        'destajo_prenda': '0.4500', 'costo_minuto': '0.2500', 'eficiencia': '80.00', 'costo_prenda': '1.0000',
        'lineas': [{'color': 'BLANCO', 'talla': 'L', 'cantidad': 200}, {'color': 'NEGRO', 'talla': 'S', 'cantidad': 300}, {'color': 'NEGRO', 'talla': 'M', 'cantidad': 500}]}
    assert (o['cotizacion']['margen_pct'], o['cotizacion']['detraccion']) == ('23.08', '153.40')
    assert ejecutar(url_admin_bd, """SELECT t.codigo, oc.codigo, oc.estado, oc.referencia_id::text FROM objeto_costo oc JOIN tipo_objeto_costo t ON t.id = oc.tipo_id
                                     WHERE oc.id = %s""", (o['objeto_costo_id'],)) == [('orden_recibida', 'OSC-1', 'abierto', o['id'])]


def test_talla_ajena_al_modelo_o_color_talla_repetido_no_registra(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    confeccion.parametros(url_admin_bd, e)
    m, c = confeccion.polo(url_admin_bd, e), confeccion.cliente(url_admin_bd, e)
    t = token(cliente, e['admin'])
    r = cliente.post('/api/confeccion/ordenes', headers=cabecera(t), json=_orden(m, c, lineas=[{'color': 'Negro', 'talla': 'XXL', 'cantidad': 10}]))
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'la talla XXL no es del modelo POLO-B01 (S, M, L)'})
    r = cliente.post('/api/confeccion/ordenes', headers=cabecera(t), json=_orden(m, c, lineas=[{'color': 'negro', 'talla': 'M', 'cantidad': 1}, {'color': 'NEGRO', 'talla': 'm', 'cantidad': 2}]))
    assert (r.status_code, r.json()['detalle']) == (422, [{'campo': '', 'error': 'Value error, cada color y talla va una sola vez'}])
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM documento WHERE empresa_id = %s', (e['id'],)) == [(0,)]


def test_sin_permiso_o_sin_modulo_no_registra(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    confeccion.parametros(url_admin_bd, e)
    m, c = confeccion.polo(url_admin_bd, e), confeccion.cliente(url_admin_bd, e)
    r = cliente.post('/api/confeccion/ordenes', headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))), json=_orden(m, c))
    assert (r.status_code, r.json()) == (403, {'codigo': 'NX011', 'mensaje': 'se requiere el permiso confeccion.orden.registrar (367)'})
    ejecutar(url_admin_bd, "UPDATE modulo_empresa SET estado = 'suspendido' WHERE empresa_id = %s AND modulo = 'confeccion' RETURNING modulo", (e['id'],))
    r = cliente.post('/api/confeccion/ordenes', headers=cabecera(token(cliente, e['admin'])), json=_orden(m, c))
    assert (r.status_code, r.json()['codigo']) == (409, 'NX145')
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM conf_orden WHERE empresa_id = %s', (e['id'],)) == [(0,)]


def test_cliente_de_otra_empresa_responde_404(cliente, url_admin_bd):
    a = empresa(url_admin_bd)
    b = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, a)
    confeccion.parametros(url_admin_bd, a)
    m = confeccion.polo(url_admin_bd, a)
    r = cliente.post('/api/confeccion/ordenes', headers=cabecera(token(cliente, a['admin'])), json=_orden(m, confeccion.cliente(url_admin_bd, b)))
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'cliente inexistente'})


def test_fechas_incoherentes_y_datos_extra_responden_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.post('/api/confeccion/ordenes', headers=cabecera(token(cliente, e['admin'])),
                     json=_orden('00000000-0000-0000-0000-000000000000', '00000000-0000-0000-0000-000000000000', fecha_entrega='2026-11-01'))
    assert (r.status_code, r.json()['detalle']) == (422, [{'campo': '', 'error': 'Value error, la entrega no puede ser anterior a la recepción'}])


def test_sin_token_responde_401(cliente):
    r = cliente.post('/api/confeccion/ordenes', json={})
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
