import uuid

from tests.integration.utils import agro
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol


def test_el_vale_descarga_el_kardex_al_costo_promedio_y_lo_carga_a_la_orden(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    m = agro.en_planta(url_admin_bd, cliente, e, t)
    x = cliente.post('/api/agro/procesos', json={'fecha': '2026-12-04', 'item_id': m['paprika']}, headers=cabecera(t)).json()
    r = cliente.post(f"/api/agro/procesos/{x['id']}/lotes", json={'fecha': '2026-12-04', 'recepcion_id': m['recepcion']['id'], 'kilos': '1000', 'almacen': 'principal'},
                     headers=cabecera(t))
    assert (r.status_code, r.json()) == (201, agro.proceso_esperado(x, m))
    assert ejecutar(url_admin_bd, """SELECT k.tipo, k.cantidad_base::text, k.costo_total::text FROM movimiento_inventario k JOIN evento v ON v.id = k.evento_id
                                     WHERE v.tipo = 'agro.consumo_producto' AND k.empresa_id = %s""", (e['id'],)) == [('consumo', '1000.000000', '11100.00')]
    assert ejecutar(url_admin_bd, """SELECT c.codigo, l.cargo::text, l.abono::text FROM asiento a JOIN asiento_linea l ON l.empresa_id = a.empresa_id AND l.asiento_id = a.id
                                     JOIN cuenta c ON c.id = l.cuenta_id JOIN evento v ON v.id = a.evento_id WHERE v.tipo = 'agro.consumo_producto' AND a.empresa_id = %s
                                     ORDER BY l.orden""", (e['id'],)) == [('612101', '11100.00', '0.00'), ('241101', '0.00', '11100.00'), ('921101', '11100.00', '0.00'),
                                                                         ('791101', '0.00', '11100.00')]
    r = cliente.post(f"/api/agro/procesos/{x['id']}/lotes", json={'fecha': '2026-12-04', 'recepcion_id': m['recepcion']['id'], 'kilos': '1000.001', 'almacen': 'PRINCIPAL'},
                     headers=cabecera(t))
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'de la recepción TBR-1 quedan 1000.000 kg por procesar'})


def test_recepcion_por_evaluar_de_otro_producto_o_anterior_no_entra(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    m = agro.en_planta(url_admin_bd, cliente, e, t)
    x = cliente.post('/api/agro/procesos', json={'fecha': '2026-12-04', 'item_id': m['paprika']}, headers=cabecera(t)).json()
    url = f"/api/agro/procesos/{x['id']}/lotes"
    nueva = agro.recepcion(cliente, t, m, guia='EG01-126')
    ajo = agro.recepcion(cliente, t, m, guia='EG01-127', item_id=m['ajo'])
    for rec, fecha, codigo, mensaje in ((nueva['id'], '2026-12-04', 409, 'la recepción TBR-2 está por evaluar: entra al proceso lo aceptado en calidad'),
                                        (ajo['id'], '2026-12-04', 422, 'la recepción TBR-3 es de AJO-NAP y la orden procesa PAP-SEC'),
                                        (str(uuid.uuid4()), '2026-12-04', 404, 'recepción inexistente')):
        r = cliente.post(url, json={'fecha': fecha, 'recepcion_id': rec, 'kilos': '10', 'almacen': 'PRINCIPAL'}, headers=cabecera(t))
        assert (r.status_code, r.json()['mensaje']) == (codigo, mensaje)
    r = cliente.post(url, json={'fecha': '2026-12-03', 'recepcion_id': m['recepcion']['id'], 'kilos': '10', 'almacen': 'PRINCIPAL'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'el vale no puede ser anterior a la orden de proceso'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM agr_proceso_lote WHERE empresa_id = %s', (e['id'],)) == [(0,)]


def test_sin_almacenes_409_datos_invalidos_422_consulta_403_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    m = agro.preparar_liquidacion(url_admin_bd, cliente, e, t)
    rec = agro.aceptada(cliente, t, m)
    x = cliente.post('/api/agro/procesos', json={'fecha': '2026-12-04', 'item_id': m['paprika']}, headers=cabecera(t)).json()
    url = f"/api/agro/procesos/{x['id']}/lotes"
    cuerpo = {'fecha': '2026-12-04', 'recepcion_id': rec['id'], 'kilos': '10', 'almacen': 'PRINCIPAL'}
    r = cliente.post(url, json=cuerpo, headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'MODULO', 'mensaje': 'el producto entra al proceso desde el kárdex: la empresa no tiene contratado el módulo Almacenes'})
    for cambio in ({'kilos': '0'}, {'kilos': '1.0001'}, {'almacen': "P'--"}, {'recepcion_id': 'x'}, {'x': 1}):
        assert (cliente.post(url, json={**cuerpo, **cambio}, headers=cabecera(t)).status_code, cambio) == (422, cambio)
    assert cliente.post(url, json=cuerpo, headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta')))).status_code == 403
    assert cliente.post(url, json=cuerpo).status_code == 401
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM agr_proceso_lote WHERE empresa_id = %s', (e['id'],)) == [(0,)]
