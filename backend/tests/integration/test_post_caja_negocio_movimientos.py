"""POST /api/caja-negocio/movimientos: venta o gasto de la Caja del negocio con su asiento (D-259)."""
from tests.integration.utils import caja_negocio
from tests.integration.utils.compras import lineas_asiento
from tests.integration.utils.datos import (
    cabecera,
    ejecutar,
    empresa,
    token,
    usuario_con_rol,
)

URL = '/api/caja-negocio/movimientos'
DINAMICOS = ('id', 'registro', 'hora', 'asiento_id')


def test_venta_de_servicio_en_efectivo_y_por_yape_con_su_asiento(cliente, url_admin_bd):
    e = empresa(url_admin_bd, edicion='enterprise')
    t = token(cliente, e['admin'])
    ids = caja_negocio.negocio(cliente, t, giro='servicio')
    r = cliente.post(URL, headers=cabecera(t), json={'fecha': '2026-12-20', 'concepto_id': ids['corte'], 'colaborador_id': ids['mario'], 'medio': 'efectivo'})
    m = r.json()
    assert r.status_code == 201
    assert {k: v for k, v in m.items() if k not in DINAMICOS} == {'tipo': 'venta', 'fecha': '2026-12-20', 'concepto_id': ids['corte'], 'concepto': 'Corte',
                                                                 'colaborador_id': ids['mario'], 'colaborador': 'Mario', 'cliente_id': None, 'cliente': None, 'medio': 'efectivo', 'importe': '25.00',
                                                                 'nota': None, 'anulado': False, 'motivo_anulacion': None, 'asiento_anulacion_id': None}
    assert m['registro'].startswith('CJN') and len(m['hora']) == 5
    assert lineas_asiento(url_admin_bd, m['asiento_id']) == [('101101', '25.00', '0.00', None), ('703203', '0.00', '25.00', None)]
    r = cliente.post(URL, headers=cabecera(t), json={'fecha': '2026-12-20', 'concepto_id': ids['tinte'], 'medio': 'yape', 'importe': '60.50', 'nota': 'Tinte rubio'})
    assert (r.status_code, r.json()['importe'], r.json()['nota'], r.json()['colaborador']) == (201, '60.50', 'Tinte rubio', None)
    assert lineas_asiento(url_admin_bd, r.json()['asiento_id']) == [('104101', '60.50', '0.00', None), ('703203', '0.00', '60.50', None)]
    assert ejecutar(url_admin_bd, 'SELECT tipo, medio, importe::text FROM cjn_movimiento WHERE empresa_id = %s ORDER BY importe', (e['id'],)) == [
        ('venta', 'efectivo', '25.00'), ('venta', 'yape', '60.50')]


def test_venta_de_mercaderia_va_a_701201_y_el_gasto_no_genera_asiento(cliente, url_admin_bd):
    e = empresa(url_admin_bd, edicion='enterprise')
    t = token(cliente, e['admin'])
    ids = caja_negocio.negocio(cliente, t, giro='mercaderia')
    r = cliente.post(URL, headers=cabecera(t), json={'fecha': '2026-12-21', 'concepto_id': ids['corte'], 'medio': 'plin', 'importe': '12.00'})
    assert lineas_asiento(url_admin_bd, r.json()['asiento_id']) == [('104101', '12.00', '0.00', None), ('701201', '0.00', '12.00', None)]
    r = cliente.post(URL, headers=cabecera(t), json={'fecha': '2026-12-21', 'concepto_id': ids['luz'], 'medio': 'efectivo', 'importe': '80.00'})
    assert (r.status_code, r.json()['tipo'], r.json()['asiento_id']) == (201, 'gasto', None)


def test_sin_contabilidad_se_anota_sin_asiento(cliente, url_admin_bd):
    # D-013: la microapp funciona sola, en la edición NEXIA Microapps, sin Contabilidad
    e = empresa(url_admin_bd, edicion='micro')
    t = token(cliente, e['admin'])
    ids = caja_negocio.negocio(cliente, t)
    r = cliente.post(URL, headers=cabecera(t), json={'fecha': '2026-12-20', 'concepto_id': ids['corte'], 'medio': 'efectivo'})
    assert (r.status_code, r.json()['importe'], r.json()['asiento_id']) == (201, '25.00', None)
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM asiento WHERE empresa_id = %s', (e['id'],)) == [(0,)]


def test_reglas_del_negocio(cliente, url_admin_bd):
    e = empresa(url_admin_bd, edicion='micro')
    t = token(cliente, e['admin'])
    r = cliente.post('/api/caja-negocio/conceptos', headers=cabecera(t), json={'tipo': 'venta', 'nombre': 'Afeitado', 'precio': '15.00'})
    r = cliente.post(URL, headers=cabecera(t), json={'fecha': '2026-12-20', 'concepto_id': r.json()['id'], 'medio': 'efectivo'})
    assert (r.status_code, r.json()) == (409, {'codigo': 'CONFIGURACION', 'mensaje': 'configure primero el nombre y el giro del negocio'})
    ids = caja_negocio.negocio(cliente, t)
    r = cliente.post(URL, headers=cabecera(t), json={'fecha': '2026-12-20', 'concepto_id': ids['tinte'], 'medio': 'efectivo'})
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'el concepto Tinte no tiene precio: indique el importe'})
    r = cliente.post(URL, headers=cabecera(t), json={'fecha': '2026-12-20', 'concepto_id': ids['luz'], 'colaborador_id': ids['mario'], 'medio': 'efectivo', 'importe': '5.00'})
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'el colaborador solo se anota en las ventas'})
    r = cliente.post(URL, headers=cabecera(t), json={'fecha': '2099-01-01', 'concepto_id': ids['corte'], 'medio': 'efectivo'})
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'la fecha no puede ser posterior a hoy'})
    cliente.put(f"/api/caja-negocio/conceptos/{ids['corte']}", headers=cabecera(t), json={'nombre': 'Corte', 'precio': '25.00', 'activo': False})
    r = cliente.post(URL, headers=cabecera(t), json={'fecha': '2026-12-20', 'concepto_id': ids['corte'], 'medio': 'efectivo'})
    assert (r.status_code, r.json()) == (409, {'codigo': 'ESTADO', 'mensaje': 'el concepto Corte está desactivado'})
    cliente.put(f"/api/caja-negocio/colaboradores/{ids['mario']}", headers=cabecera(t), json={'nombre': 'Mario', 'activo': False})
    r = cliente.post(URL, headers=cabecera(t), json={'fecha': '2026-12-20', 'concepto_id': ids['tinte'], 'colaborador_id': ids['mario'], 'medio': 'efectivo', 'importe': '9.00'})
    assert (r.status_code, r.json()) == (409, {'codigo': 'ESTADO', 'mensaje': 'el colaborador Mario está desactivado'})
    caja_negocio.anotar(cliente, t, ids['tinte'], '2026-12-19', importe='30.00')
    assert cliente.post('/api/caja-negocio/cierres', headers=cabecera(t), json={'fecha': '2026-12-19', 'efectivo_contado': '30.00'}).status_code == 201
    r = cliente.post(URL, headers=cabecera(t), json={'fecha': '2026-12-19', 'concepto_id': ids['tinte'], 'medio': 'efectivo', 'importe': '10.00'})
    assert (r.status_code, r.json()) == (409, {'codigo': 'ESTADO', 'mensaje': 'la caja del 2026-12-19 ya está cerrada'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM cjn_movimiento WHERE empresa_id = %s', (e['id'],)) == [(1,)]


def test_concepto_o_colaborador_de_otra_empresa_404(cliente, url_admin_bd):
    otra = empresa(url_admin_bd, edicion='micro')
    ajenos = caja_negocio.negocio(cliente, token(cliente, otra['admin']))
    e = empresa(url_admin_bd, edicion='micro')
    t = token(cliente, e['admin'])
    ids = caja_negocio.negocio(cliente, t)
    r = cliente.post(URL, headers=cabecera(t), json={'fecha': '2026-12-20', 'concepto_id': ajenos['corte'], 'medio': 'efectivo'})
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'concepto inexistente'})
    r = cliente.post(URL, headers=cabecera(t), json={'fecha': '2026-12-20', 'concepto_id': ids['corte'], 'colaborador_id': ajenos['mario'], 'medio': 'efectivo'})
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'colaborador inexistente'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM cjn_movimiento WHERE empresa_id IN (%s, %s)', (e['id'], otra['id'])) == [(0,)]


def test_datos_invalidos_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd, edicion='micro')
    t = token(cliente, e['admin'])
    ids = caja_negocio.negocio(cliente, t)
    base = {'fecha': '2026-12-20', 'concepto_id': ids['corte'], 'medio': 'efectivo'}
    for cambio in ({'medio': 'tarjeta'}, {'importe': '0'}, {'importe': '1.005'}, {'concepto_id': 'x'}, {'colaborador_id': '1'}, {'fecha': '20-12-2026'},
                   {'nota': ''}, {'nota': 'x' * 121}, {'extra': 1}, {'medio': None}):
        assert cliente.post(URL, headers=cabecera(t), json={**base, **cambio}).status_code == 422, cambio
    r = cliente.post(URL, headers=cabecera(t), json={**base, 'fecha': '2026-02-30'})
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'fecha inválida: 2026-02-30'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM cjn_movimiento WHERE empresa_id = %s', (e['id'],)) == [(0,)]


def test_sin_modulo_403_sin_permiso_403_y_sin_token_401(cliente, url_admin_bd):
    cuerpo = {'fecha': '2026-12-20', 'concepto_id': '00000000-0000-0000-0000-000000000000', 'medio': 'efectivo'}
    r = cliente.post(URL, headers=cabecera(token(cliente, empresa(url_admin_bd)['admin'])), json=cuerpo)
    assert (r.status_code, r.json()) == (403, {'codigo': 'MODULO', 'mensaje': 'la empresa no tiene contratada la microapp Caja del negocio'})
    e = empresa(url_admin_bd, edicion='micro')
    r = cliente.post(URL, headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))), json=cuerpo)
    assert (r.status_code, r.json()['codigo']) == (403, 'NX011')
    r = cliente.post(URL, json=cuerpo)
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})


def test_la_venta_lleva_al_cliente_y_el_gasto_no(cliente, url_admin_bd):
    e = empresa(url_admin_bd, edicion='micro')
    t = token(cliente, e['admin'])
    ids = caja_negocio.negocio(cliente, t)
    k = cliente.post('/api/caja-negocio/clientes', headers=cabecera(t), json={'nombre': 'Jorge', 'telefono': '51987654321'}).json()['id']
    r = cliente.post(URL, headers=cabecera(t), json={'fecha': '2026-12-20', 'concepto_id': ids['corte'], 'cliente_id': k, 'medio': 'efectivo'})
    assert (r.status_code, r.json()['cliente_id'], r.json()['cliente']) == (201, k, 'Jorge')
    r = cliente.post(URL, headers=cabecera(t), json={'fecha': '2026-12-20', 'concepto_id': ids['luz'], 'cliente_id': k, 'medio': 'efectivo', 'importe': '5.00'})
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'el cliente solo se anota en las ventas'})
    otra = empresa(url_admin_bd, edicion='micro')
    ajeno = cliente.post('/api/caja-negocio/clientes', headers=cabecera(token(cliente, otra['admin'])), json={'nombre': 'Jorge'}).json()['id']
    r = cliente.post(URL, headers=cabecera(t), json={'fecha': '2026-12-20', 'concepto_id': ids['corte'], 'cliente_id': ajeno, 'medio': 'efectivo'})
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'cliente inexistente'})
    cliente.put(f'/api/caja-negocio/clientes/{k}', headers=cabecera(t), json={'nombre': 'Jorge', 'activo': False})
    r = cliente.post(URL, headers=cabecera(t), json={'fecha': '2026-12-20', 'concepto_id': ids['corte'], 'cliente_id': k, 'medio': 'efectivo'})
    assert (r.status_code, r.json()) == (409, {'codigo': 'ESTADO', 'mensaje': 'el cliente Jorge está desactivado'})
    assert cliente.post(URL, headers=cabecera(t), json={'fecha': '2026-12-20', 'concepto_id': ids['corte'], 'cliente_id': 'x', 'medio': 'efectivo'}).status_code == 422
    assert ejecutar(url_admin_bd, 'SELECT tipo, cliente_id::text FROM cjn_movimiento WHERE empresa_id = %s', (e['id'],)) == [('venta', k)]
