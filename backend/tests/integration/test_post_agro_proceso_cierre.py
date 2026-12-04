import uuid

from tests.integration.utils import agro
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol

ASIENTO = """SELECT v.tipo, c.codigo, l.cargo::text, l.abono::text FROM asiento a JOIN asiento_linea l ON l.empresa_id = a.empresa_id AND l.asiento_id = a.id
             JOIN cuenta c ON c.id = l.cuenta_id JOIN evento v ON v.id = a.evento_id WHERE v.tipo IN ('agro.ingreso_cajas', 'agro.ingreso_descarte') AND a.empresa_id = %s
             ORDER BY v.tipo, l.orden"""


def test_cierra_al_costo_real_el_descarte_a_valor_neto_de_realizacion_y_las_cajas_por_kilos(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    m = agro.en_planta(url_admin_bd, cliente, e, t)
    p = agro.producido(cliente, t, agro.proceso(cliente, t, m))
    r = cliente.post(f"/api/agro/procesos/{p['id']}/cierre", json={'fecha': '2026-12-06', 'almacen': 'principal', 'descarte_item_id': m['descarte'], 'valor_kilo_nacional': '4.50'},
                     headers=cabecera(t))
    # 11,100.00 de producto; descarte nacional 60 kg × 4.50 = 270.00; cajas 10,830.00 ÷ 900 kg = 12.0333
    cierre = {'fecha': '2026-12-06', 'registro': 'CPA-1', 'kilos_entrada': '1000.000', 'kilos_cajas': '900.000', 'kilos_nacional': '60.000', 'kilos_desecho': '20.000',
              'merma': '20.000', 'material': '11100.00', 'mano_obra': '0.00', 'servicio': '0.00', 'cif_variable': '0.00', 'cif_fijo': '0.00', 'valor_kilo_nacional': '4.5000',
              'costo_descarte': '270.00', 'costo_cajas': '10830.00', 'costo_kilo': '12.0333', 'almacen': 'PRINCIPAL'}
    assert (r.status_code, r.json()['estado'], r.json()['cierre']) == (201, 'cerrada', cierre)
    assert ejecutar(url_admin_bd, """SELECT i.codigo, k.cantidad_base::text, k.costo_total::text FROM movimiento_inventario k JOIN evento v ON v.id = k.evento_id
                                     JOIN lote l ON l.id = k.lote_id JOIN item i ON i.id = l.item_id
                                     WHERE v.tipo IN ('agro.ingreso_cajas', 'agro.ingreso_descarte') AND k.empresa_id = %s ORDER BY i.codigo""", (e['id'],)) == [
        ('PAP-CJ10', '15.000000', '1805.00'), ('PAP-CJ25', '30.000000', '9025.00'), ('PAP-DES', '60.000000', '270.00')]
    assert ejecutar(url_admin_bd, ASIENTO, (e['id'],)) == [('agro.ingreso_cajas', '211101', '10830.00', '0.00'), ('agro.ingreso_cajas', '711101', '0.00', '10830.00'),
                                                          ('agro.ingreso_descarte', '222101', '270.00', '0.00'), ('agro.ingreso_descarte', '712101', '0.00', '270.00')]
    assert ejecutar(url_admin_bd, 'SELECT estado FROM objeto_costo WHERE id = %s', (p['objeto_id'],)) == [('cerrado',)]
    r = cliente.post(f"/api/agro/procesos/{p['id']}/cierre", json={'fecha': '2026-12-07', 'almacen': 'PRINCIPAL'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'ESTADO', 'mensaje': 'la orden de proceso OPA-1 está cerrada'})


def test_sin_cajas_409_descarte_sin_valor_o_que_vale_mas_que_el_costo_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    m = agro.en_planta(url_admin_bd, cliente, e, t)
    p = agro.proceso(cliente, t, m)
    url = f"/api/agro/procesos/{p['id']}/cierre"
    r = cliente.post(url, json={'fecha': '2026-12-06', 'almacen': 'PRINCIPAL'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'PENDIENTE', 'mensaje': 'la orden de proceso OPA-1 no tiene cajas producidas'})
    agro.producido(cliente, t, p)
    r = cliente.post(url, json={'fecha': '2026-12-06', 'almacen': 'PRINCIPAL'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'hay 60.000 kg de descarte para el mercado nacional: indique su ítem y su valor neto de realización por kilo'})
    r = cliente.post(url, json={'fecha': '2026-12-06', 'almacen': 'PRINCIPAL', 'descarte_item_id': m['descarte'], 'valor_kilo_nacional': '200'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'el descarte vendible (12000.00) vale más que el costo de la orden (11100.00)'})
    r = cliente.post(url, json={'fecha': '2026-12-06', 'almacen': 'PRINCIPAL', 'descarte_item_id': str(uuid.uuid4()), 'valor_kilo_nacional': '1'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'ítem de descarte inexistente'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM agr_proceso_cierre WHERE empresa_id = %s', (e['id'],)) == [(0,)]
    assert ejecutar(url_admin_bd, 'SELECT estado FROM objeto_costo WHERE id = %s', (p['objeto_id'],)) == [('abierto',)]


def test_datos_invalidos_422_otra_empresa_404_consulta_403_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    m = agro.en_planta(url_admin_bd, cliente, e, t)
    p = agro.producido(cliente, t, agro.proceso(cliente, t, m))
    url = f"/api/agro/procesos/{p['id']}/cierre"
    cuerpo = {'fecha': '2026-12-06', 'almacen': 'PRINCIPAL', 'descarte_item_id': m['descarte'], 'valor_kilo_nacional': '4.5'}
    for cambio in ({'valor_kilo_nacional': None}, {'descarte_item_id': None}, {'valor_kilo_nacional': '0'}, {'almacen': "P'--"}, {'fecha': '2026-12-01'}, {'x': 1}):
        r = cliente.post(url, json={**cuerpo, **cambio}, headers=cabecera(t))
        assert (r.status_code, cambio) == (422, cambio)
    otra = empresa(url_admin_bd)
    agro.activar(url_admin_bd, otra)
    for i in (p['id'], str(uuid.uuid4())):
        r = cliente.post(f'/api/agro/procesos/{i}/cierre', json=cuerpo, headers=cabecera(token(cliente, otra['admin'])))
        assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'orden de proceso inexistente'})
    assert cliente.post(url, json=cuerpo, headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta')))).status_code == 403
    assert cliente.post(url, json=cuerpo).status_code == 401
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM agr_proceso_cierre WHERE empresa_id = %s', (e['id'],)) == [(0,)]
