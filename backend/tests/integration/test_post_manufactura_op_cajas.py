import uuid

from tests.integration.utils import manufactura
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol


def _empacar(cliente, t, x, cajas, fecha='2026-12-05'):
    return cliente.post(f"/api/manufactura/ops/{x['id']}/cajas", json={'fecha': fecha, 'cajas': cajas}, headers=cabecera(t))


def test_empaca_por_rangos_de_cajas_iguales_con_el_formato_del_packing_list(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = manufactura.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    x = manufactura.op(cliente, t, m)
    manufactura.con_tallas(cliente, t, x)
    manufactura.terminada(cliente, t, x)
    r = _empacar(cliente, t, x, [manufactura.caja(1, 10, 'm'), manufactura.caja(11, 22, 'S', 25, 'navy')])
    y = r.json()
    assert (r.status_code, y['cajas'][0], y['tallas'], y['totales']) == (201, {
        'desde': 1, 'hasta': 10, 'fecha': '2026-12-05', 'color': 'NAVY', 'talla': 'M', 'prendas_caja': 24, 'prendas': 240, 'peso_neto': '6.500', 'peso_bruto': '7.100',
        'largo': '60.0', 'ancho': '40.0', 'alto': '30.0'}, [
        {'color': 'NAVY', 'talla': 'L', 'programado': 300, 'empacado': 0, 'cajas': 0, 'saldo': 0, 'falta': 300},
        {'color': 'NAVY', 'talla': 'M', 'programado': 400, 'empacado': 240, 'cajas': 10, 'saldo': 0, 'falta': 160},
        {'color': 'NAVY', 'talla': 'S', 'programado': 300, 'empacado': 300, 'cajas': 12, 'saldo': 0, 'falta': 0}],
        {'programado': 1000, 'empacado': 540, 'cajas': 22, 'saldo': 0, 'falta': 460})
    assert ejecutar(url_admin_bd, 'SELECT desde, hasta, talla, prendas_caja FROM mfg_caja WHERE op_id = %s ORDER BY desde', (x['id'],)) == [(1, 10, 'M', 24), (11, 22, 'S', 25)]


def test_no_cruza_cajas_ni_pasa_de_lo_programado_o_de_lo_terminado(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = manufactura.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    x = manufactura.op(cliente, t, m)
    r = _empacar(cliente, t, x, [manufactura.caja(1, 1)])
    assert (r.status_code, r.json()) == (409, {'codigo': 'PENDIENTE', 'mensaje': 'la OP OPR-1 no tiene su distribución por color y talla'})
    manufactura.con_tallas(cliente, t, x)
    r = _empacar(cliente, t, x, [manufactura.caja(1, 1)])
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'empacado y saldos llegarían a 24 y en Acabado salen terminadas 0'})
    manufactura.terminada(cliente, t, x)
    assert _empacar(cliente, t, x, [manufactura.caja(1, 10)]).status_code == 201
    r = _empacar(cliente, t, x, [manufactura.caja(20, 21), manufactura.caja(10, 12)])
    assert (r.status_code, r.json()) == (409, {'codigo': 'CONFLICTO', 'mensaje': 'cajas ya numeradas en la OP OPR-1: 10-12'})
    r = _empacar(cliente, t, x, [manufactura.caja(11, 11, 'XL')])
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'la OP OPR-1 no tiene programado: NAVY XL'})
    r = _empacar(cliente, t, x, [manufactura.caja(11, 17)])
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'pasa de lo programado: NAVY M (quedan 160, trae 168)'})
    assert _empacar(cliente, t, x, [manufactura.caja(11, 16, prendas_caja=25), manufactura.caja(17, 28, 'S', 25)]).status_code == 201
    r = _empacar(cliente, t, x, [manufactura.caja(29, 41, 'L', 23)])
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'empacado y saldos llegarían a 989 y en Acabado salen terminadas 960'})
    r = _empacar(cliente, t, x, [manufactura.caja(29, 29, 'L')], fecha='2026-11-30')
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'el empaque no puede ser anterior a la OP'})
    for c in ({**manufactura.caja(2, 1)}, {**manufactura.caja(29, 29), 'peso_bruto': '6.4'}, {**manufactura.caja(0, 1)}, {**manufactura.caja(29, 29), 'prendas_caja': 0},
              {**manufactura.caja(29, 29), 'largo': '0'}, {**manufactura.caja(29, 29), 'talla': "M' OR '1'='1"}, {**manufactura.caja(29, 29), 'x': 1}):
        assert (_empacar(cliente, t, x, [c]).status_code, c) == (422, c)
    assert _empacar(cliente, t, x, []).status_code == 422
    assert ejecutar(url_admin_bd, 'SELECT count(*), sum((hasta - desde + 1) * prendas_caja) FROM mfg_caja WHERE op_id = %s', (x['id'],)) == [(3, 690)]


def test_otra_empresa_404_consulta_403_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = manufactura.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    x = manufactura.op(cliente, t, m)
    otra = empresa(url_admin_bd)
    manufactura.activar(url_admin_bd, otra)
    for i in (x['id'], str(uuid.uuid4())):
        r = _empacar(cliente, token(cliente, otra['admin']), {'id': i}, [manufactura.caja(1, 1)])
        assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'OP inexistente'})
    assert _empacar(cliente, token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta')), x, [manufactura.caja(1, 1)]).status_code == 403
    assert cliente.post(f"/api/manufactura/ops/{x['id']}/cajas", json={'fecha': '2026-12-05', 'cajas': [manufactura.caja(1, 1)]}).status_code == 401


def test_sin_el_submodulo_acabado_403_pero_la_distribucion_por_talla_sigue(cliente, url_admin_bd):
    # D-168: Acabado se desmonta por separado; la distribución por talla es del núcleo de la OP
    e = empresa(url_admin_bd)
    m = manufactura.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    x = manufactura.op(cliente, t, m)
    manufactura.sin_submodulo(url_admin_bd, e, 'acabado')
    manufactura.con_tallas(cliente, t, x)
    manufactura.terminada(cliente, t, x)
    r = _empacar(cliente, t, x, [manufactura.caja(1, 1)])
    assert (r.status_code, r.json()) == (403, {'codigo': 'MODULO', 'mensaje': 'la empresa no tiene contratado el módulo Manufactura · Acabado'})
    r = cliente.post(f"/api/manufactura/ops/{x['id']}/saldos", json={'fecha': '2026-12-05', 'color': 'NAVY', 'talla': 'L', 'cantidad': 1}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (403, {'codigo': 'MODULO', 'mensaje': 'la empresa no tiene contratado el módulo Manufactura · Acabado'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM mfg_caja WHERE op_id = %s', (x['id'],)) == [(0,)]
