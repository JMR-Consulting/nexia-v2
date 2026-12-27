"""PUT /api/mi-puesto/cierres/{fecha}: cierre del día del puesto con su asiento; corregirlo anula el anterior (D-264)."""
from tests.integration.utils import mi_puesto
from tests.integration.utils.compras import lineas_asiento
from tests.integration.utils.datos import (
    cabecera,
    ejecutar,
    empresa,
    token,
    usuario_con_rol,
)

URL = '/api/mi-puesto/cierres/{}'
DINAMICOS = ('id', 'registro', 'asiento_id')
VACIO = {'kg_comprados': None, 'precio_kg': None, 'kg_merma': None, 'subproductos': None, 'merma_soles': None, 'platos': None}


def test_cierre_de_polleria_con_kilos_y_su_asiento(cliente, url_admin_bd):
    e = empresa(url_admin_bd, edicion='enterprise')
    t = token(cliente, e['admin'])
    mi_puesto.puesto(cliente, t, 'polleria')
    r = cliente.put(URL.format('2026-12-20'), headers=cabecera(t), json={'efectivo': '600', 'billetera': '250.50', 'compras': '620', 'kg_comprados': '80',
                                                                         'precio_kg': '7.50', 'kg_merma': '6.4', 'subproductos': '45'})
    c = r.json()
    assert (r.status_code, {k: v for k, v in c.items() if k not in DINAMICOS}) == (200, {
        'fecha': '2026-12-20', 'efectivo': '600.00', 'billetera': '250.50', 'ventas': '850.50', 'compras': '620.00', 'ganancia': '230.50',
        'kg_comprados': '80.00', 'precio_kg': '7.50', 'kg_merma': '6.40', 'subproductos': '45.00', 'merma_soles': None, 'platos': None,
        'anulado': False, 'motivo_anulacion': None})
    assert c['registro'].startswith('MPT')
    assert lineas_asiento(url_admin_bd, c['asiento_id']) == [('101101', '600.00', '0.00', None), ('104101', '250.50', '0.00', None), ('701201', '0.00', '850.50', None)]


def test_menu_va_a_702201_y_sin_venta_no_hay_asiento(cliente, url_admin_bd):
    t = token(cliente, empresa(url_admin_bd, edicion='enterprise')['admin'])
    mi_puesto.puesto(cliente, t, 'menu')
    c = mi_puesto.cerrar(cliente, t, '2026-12-20', billetera='300', compras='180', platos=40)
    assert (c['platos'], lineas_asiento(url_admin_bd, c['asiento_id'])) == (40, [('104101', '300.00', '0.00', None), ('702201', '0.00', '300.00', None)])
    c = mi_puesto.cerrar(cliente, t, '2026-12-21', compras='90')
    assert (c['ventas'], c['ganancia'], c['asiento_id']) == ('0.00', '-90.00', None)


def test_corregir_anula_el_cierre_anterior_con_su_asiento_espejo(cliente, url_admin_bd):
    e = empresa(url_admin_bd, edicion='enterprise')
    t = token(cliente, e['admin'])
    mi_puesto.puesto(cliente, t, 'abarrotes')
    primero = mi_puesto.cerrar(cliente, t, '2026-12-20', efectivo='500', compras='300')
    # los mismos números no crean otro cierre
    assert mi_puesto.cerrar(cliente, t, '2026-12-20', efectivo='500.00', compras='300') == primero
    segundo = mi_puesto.cerrar(cliente, t, '2026-12-20', efectivo='520', compras='300')
    assert (segundo['efectivo'], segundo['id'] != primero['id']) == ('520.00', True)
    assert ejecutar(url_admin_bd, 'SELECT efectivo::text, anulado, motivo_anulacion FROM mpt_cierre WHERE empresa_id = %s ORDER BY creado_en', (e['id'],)) == [
        ('500.00', True, 'Corrección del cierre del día'), ('520.00', False, None)]
    espejo = ejecutar(url_admin_bd, """SELECT a.id::text FROM asiento a JOIN evento v ON v.id = a.evento_id
                                       WHERE v.documento_id = %s AND v.tipo = 'mi_puesto.cierre_anulado'""", (primero['id'],))[0][0]
    assert lineas_asiento(url_admin_bd, espejo) == [('701201', '500.00', '0.00', None), ('101101', '0.00', '500.00', None)]


def test_sin_contabilidad_cierra_sin_asiento(cliente, url_admin_bd):
    # D-013: la microapp funciona sola en la edición NEXIA Microapps
    e = empresa(url_admin_bd, edicion='micro')
    t = token(cliente, e['admin'])
    mi_puesto.puesto(cliente, t, 'bazar')
    c = mi_puesto.cerrar(cliente, t, '2026-12-20', efectivo='120')
    assert (c['ventas'], c['asiento_id']) == ('120.00', None)
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM asiento WHERE empresa_id = %s', (e['id'],)) == [(0,)]


def test_cada_rubro_anota_solo_lo_suyo(cliente, url_admin_bd):
    t = token(cliente, empresa(url_admin_bd, edicion='micro')['admin'])
    r = cliente.put(URL.format('2026-12-20'), headers=cabecera(t), json={'efectivo': '1', 'billetera': '0', 'compras': '0'})
    assert (r.status_code, r.json()) == (409, {'codigo': 'CONFIGURACION', 'mensaje': 'configure primero el nombre y el rubro del puesto'})
    mi_puesto.puesto(cliente, t, 'verduras')
    base = {'efectivo': '100', 'billetera': '0', 'compras': '80'}
    for extra, mensaje in (({'platos': 3}, 'el rubro Verduras no anota platos vendidos'), ({'kg_comprados': '5'}, 'el rubro Verduras no anota kilos comprados')):
        r = cliente.put(URL.format('2026-12-20'), headers=cabecera(t), json={**base, **extra})
        assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': mensaje})
    assert mi_puesto.cerrar(cliente, t, '2026-12-20', **base, merma_soles='12.5')['merma_soles'] == '12.50'
    mi_puesto.puesto(cliente, t, 'carnes')
    for extra, mensaje in (({'kg_merma': '2'}, 'indique los kilos comprados'), ({'kg_comprados': '10', 'kg_merma': '10'}, 'la merma debe ser menor que los kilos comprados')):
        r = cliente.put(URL.format('2026-12-21'), headers=cabecera(t), json={**base, **extra})
        assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': mensaje})


def test_datos_invalidos_responden_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd, edicion='micro')
    t = token(cliente, e['admin'])
    mi_puesto.puesto(cliente, t, 'polleria')
    for cuerpo, campo in (({'efectivo': '-1', 'billetera': '0', 'compras': '0'}, 'efectivo'), ({'efectivo': '1.234', 'billetera': '0', 'compras': '0'}, 'efectivo'),
                          ({'efectivo': '1', 'compras': '0'}, 'billetera'), ({'efectivo': '1', 'billetera': '0', 'compras': '0', 'extra': 1}, 'extra'),
                          ({'efectivo': '1', 'billetera': '0', 'compras': '0', 'kg_comprados': '0'}, 'kg_comprados')):
        r = cliente.put(URL.format('2026-12-20'), headers=cabecera(t), json=cuerpo)
        assert (r.status_code, r.json()['detalle'][0]['campo']) == (422, campo)
    r = cliente.put(URL.format('2999-01-01'), headers=cabecera(t), json={'efectivo': '1', 'billetera': '0', 'compras': '0'})
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'la fecha no puede ser posterior a hoy'})
    r = cliente.put(URL.format('2026-02-30'), headers=cabecera(t), json={'efectivo': '1', 'billetera': '0', 'compras': '0'})
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'fecha inválida: 2026-02-30'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM mpt_cierre WHERE empresa_id = %s', (e['id'],)) == [(0,)]


def test_sin_permiso_sin_modulo_y_sin_token(cliente, url_admin_bd):
    e = empresa(url_admin_bd, edicion='micro')
    mi_puesto.puesto(cliente, token(cliente, e['admin']), 'abarrotes')
    cuerpo = {'efectivo': '1', 'billetera': '0', 'compras': '0'}
    r = cliente.put(URL.format('2026-12-20'), headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))), json=cuerpo)
    assert (r.status_code, r.json()['codigo']) == (403, 'NX011')
    r = cliente.put(URL.format('2026-12-20'), headers=cabecera(token(cliente, empresa(url_admin_bd)['admin'])), json=cuerpo)
    assert (r.status_code, r.json()['codigo']) == (403, 'MODULO')
    r = cliente.put(URL.format('2026-12-20'), json=cuerpo)
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
