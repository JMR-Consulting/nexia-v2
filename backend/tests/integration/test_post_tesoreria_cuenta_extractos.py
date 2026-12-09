import uuid

from tests.integration.utils import tesoreria
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol
from tests.integration.utils.ventas import maestros

NOVIEMBRE = tesoreria.csv_extracto(('03/11/2026', 'ABONO TRANSF CLIENTE SAC', '00045128', '', '1,180.00'), ('11/11/2026', 'DEPOSITO EFECTIVO', '', '', '500.00'),
                                   ('12/11/2026', 'COMISION MANTENIMIENTO', '', '15.00', ''))


def _subir(cliente, t, cuenta, contenido=NOVIEMBRE, **campos):
    datos = {'saldo_inicial': '1000.00', 'saldo_final': '2665.00', 'desde': '2026-11-01', 'hasta': '2026-11-15', **campos}
    return cliente.post(f'/api/tesoreria/cuentas/{cuenta}/extractos', headers=cabecera(t), data={k: v for k, v in datos.items() if v is not None},
                        files={'archivo': ('C:\\banco\\noviembre.csv', contenido, 'text/csv')})


def test_carga_el_extracto_y_concilia_por_operacion_y_por_importe_y_fecha(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    bcp = tesoreria.cuenta(url_admin_bd, e, saldo_inicial='1000.00')
    c1 = tesoreria.cobro(cliente, t, m, bcp, '1', '1180.00', '2026-11-03', '45128')
    c2 = tesoreria.cobro(cliente, t, m, bcp, '2', '500.00', '2026-11-10')
    tesoreria.cobro(cliente, t, m, bcp, '3', '300.00', '2026-11-25')
    r = _subir(cliente, t, bcp)
    b = r.json()
    assert r.status_code == 201
    assert b == {'id': b['id'], 'cuenta_id': bcp, 'cuenta': 'BCP', 'moneda': 'PEN', 'desde': '2026-11-01', 'hasta': '2026-11-15', 'saldo_inicial': '1000.00',
                 'saldo_final': '2665.00', 'archivo': 'noviembre.csv', 'cargado_en': b['cargado_en'], 'operaciones': 3, 'conciliadas': 2,
                 'en_transito': [],
                 'resumen': {'saldo_banco': '2665.00', 'banco_sin_registrar': '-15.00', 'saldo_banco_ajustado': '2680.00', 'saldo_libros': '2680.00',
                             'en_transito': '0.00', 'saldo_libros_ajustado': '2680.00', 'diferencia': '0.00'},
                 'lineas': [{'linea': 1, 'fecha': '2026-11-03', 'descripcion': 'ABONO TRANSF CLIENTE SAC', 'operacion': '00045128', 'importe': '1180.00', 'movimiento_id': c1['id'],
                             'forma': 'automatica', 'movimiento': 'COB-1'},
                            {'linea': 2, 'fecha': '2026-11-11', 'descripcion': 'DEPOSITO EFECTIVO', 'operacion': None, 'importe': '500.00', 'movimiento_id': c2['id'],
                             'forma': 'automatica', 'movimiento': 'COB-2'},
                            {'linea': 3, 'fecha': '2026-11-12', 'descripcion': 'COMISION MANTENIMIENTO', 'operacion': None, 'importe': '-15.00', 'movimiento_id': None,
                             'forma': None, 'movimiento': None}]}
    assert ejecutar(url_admin_bd, 'SELECT linea, movimiento_id::text, forma FROM tes_extracto_linea WHERE extracto_id = %s ORDER BY linea', (b['id'],)) == [
        (1, c1['id'], 'automatica'), (2, c2['id'], 'automatica'), (3, None, None)]


def test_extracto_que_no_cuadra_con_sus_saldos_responde_422_y_no_se_guarda(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    bcp = tesoreria.cuenta(url_admin_bd, e)
    r = _subir(cliente, t, bcp, saldo_final='2600.00')
    assert (r.status_code, r.json()) == (422, {'codigo': 'DESCUADRE', 'mensaje': 'el saldo inicial 1000.00 más las operaciones 1665.00 da 2665.00, no el saldo final 2600.00: revise el archivo'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM tes_extracto WHERE empresa_id = %s', (e['id'],)) == [(0,)]


def test_periodo_que_no_cubre_las_operaciones_o_superpuesto(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    bcp = tesoreria.cuenta(url_admin_bd, e)
    r = _subir(cliente, t, bcp, desde='2026-11-05')
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'las operaciones van del 2026-11-03 al 2026-11-12: el periodo del extracto debe cubrirlas'})
    assert _subir(cliente, t, bcp).status_code == 201
    r = _subir(cliente, t, bcp, tesoreria.csv_extracto(('20/11/2026', 'X', '', '', '10.00')), saldo_inicial='2665.00', saldo_final='2675.00', desde='2026-11-10',
               hasta='2026-11-30')
    assert (r.status_code, r.json()) == (409, {'codigo': 'EXISTE', 'mensaje': 'ya hay un extracto de la cuenta BCP del 2026-11-01 al 2026-11-15'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM tes_extracto WHERE empresa_id = %s', (e['id'],)) == [(1,)]


def test_sin_periodo_lo_toma_de_las_operaciones(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    r = _subir(cliente, t, tesoreria.cuenta(url_admin_bd, e), desde=None, hasta=None)
    assert (r.status_code, r.json()['desde'], r.json()['hasta']) == (201, '2026-11-03', '2026-11-12')


def test_archivo_que_no_es_extracto_y_caja(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    r = _subir(cliente, t, tesoreria.cuenta(url_admin_bd, e), b'<html>no</html>')
    assert (r.status_code, r.json()) == (422, {'codigo': 'EXTRACTO', 'mensaje': 'no se encontró la fila de títulos con la columna «Fecha»'})
    r = _subir(cliente, t, tesoreria.cuenta(url_admin_bd, e, 'CAJA', 'caja', contable='101101'))
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'la caja no tiene extracto bancario: se concilia una cuenta de banco o la de detracciones'})


def test_saldo_con_formato_invalido_responde_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = _subir(cliente, token(cliente, e['admin']), tesoreria.cuenta(url_admin_bd, e), saldo_inicial="1000; DROP TABLE tes_extracto")
    assert (r.status_code, r.json()['detalle'][0]['campo']) == (422, 'saldo_inicial')


def test_sin_permiso_responde_403(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    bcp = tesoreria.cuenta(url_admin_bd, e)
    r = _subir(cliente, token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta')), bcp)
    assert (r.status_code, r.json()) == (403, {'codigo': 'NX011', 'mensaje': 'se requiere el permiso tesoreria.movimiento.registrar (367)'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM tes_extracto WHERE empresa_id = %s', (e['id'],)) == [(0,)]


def test_cuenta_de_otra_empresa_404_uuid_invalido_422_y_sin_token_401(cliente, url_admin_bd):
    a = empresa(url_admin_bd)
    b = empresa(url_admin_bd)
    r = _subir(cliente, token(cliente, a['admin']), tesoreria.cuenta(url_admin_bd, b))
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'cuenta de caja o banco inexistente'})
    r = _subir(cliente, token(cliente, a['admin']), 'BCP')
    assert (r.status_code, r.json()['detalle'][0]['campo']) == (422, 'cuenta_id')
    r = cliente.post(f'/api/tesoreria/cuentas/{uuid.uuid4()}/extractos', data={'saldo_inicial': '0', 'saldo_final': '0'}, files={'archivo': ('a.csv', b'x')})
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
