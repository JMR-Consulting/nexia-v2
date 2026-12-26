"""POST /api/cobranza-cuotas/cobros: cobra cuotas de la más antigua a la más nueva, con su asiento (D-260)."""
from tests.integration.utils import cobranza_cuotas as cbc
from tests.integration.utils.compras import lineas_asiento
from tests.integration.utils.datos import (
    cabecera,
    ejecutar,
    empresa,
    token,
    usuario_con_rol,
)

URL = '/api/cobranza-cuotas/cobros'


def test_cobro_cancela_lo_mas_antiguo_primero_con_su_asiento(cliente, url_admin_bd):
    e = empresa(url_admin_bd, edicion='enterprise')
    t = token(cliente, e['admin'])
    ids = cbc.junta(cliente, t)
    cbc.generar(cliente, t, '2026-11-05')
    cbc.generar(cliente, t, '2026-12-05')
    r = cliente.post(URL, headers=cabecera(t), json={'asociado_id': ids['a01'], 'fecha': '2026-12-20', 'medio': 'yape', 'importe': '70.00'})
    c = r.json()
    assert r.status_code == 201
    assert {k: v for k, v in c.items() if k not in ('id', 'registro', 'hora', 'asiento_id')} == {
        'fecha': '2026-12-20', 'asociado_id': ids['a01'], 'codigo': 'A-01', 'nombre': 'Rosa Quispe', 'medio': 'yape', 'importe': '70.00', 'anulado': False,
        'motivo_anulacion': None, 'asiento_anulacion_id': None,
        'cuotas': [{'cuota': 'Mantenimiento', 'fecha': '2026-11-01', 'importe': '40.00'}, {'cuota': 'Vigilancia', 'fecha': '2026-11-01', 'importe': '15.00'},
                   {'cuota': 'Mantenimiento', 'fecha': '2026-12-01', 'importe': '15.00'}]}
    assert c['registro'].startswith('CBC')
    assert lineas_asiento(url_admin_bd, c['asiento_id']) == [('104101', '70.00', '0.00', None), ('759101', '0.00', '70.00', None)]
    r = cliente.post(URL, headers=cabecera(t), json={'asociado_id': ids['a01'], 'fecha': '2026-12-20', 'medio': 'efectivo', 'importe': '40.00'})
    assert (r.status_code, r.json()['cuotas']) == (201, [{'cuota': 'Mantenimiento', 'fecha': '2026-12-01', 'importe': '25.00'},
                                                         {'cuota': 'Vigilancia', 'fecha': '2026-12-01', 'importe': '15.00'}])
    assert lineas_asiento(url_admin_bd, r.json()['asiento_id']) == [('101101', '40.00', '0.00', None), ('759101', '0.00', '40.00', None)]
    # el otro puesto no cambia
    assert ejecutar(url_admin_bd, 'SELECT sum(pagado)::text FROM cbc_cargo WHERE asociado_id = %s', (ids['a02'],)) == [('0.00',)]


def test_sin_deuda_importe_mayor_a_la_deuda_y_sin_contabilidad(cliente, url_admin_bd):
    e = empresa(url_admin_bd, edicion='micro')
    t = token(cliente, e['admin'])
    ids = cbc.junta(cliente, t)
    r = cliente.post(URL, headers=cabecera(t), json={'asociado_id': ids['a01'], 'fecha': '2026-12-20', 'medio': 'efectivo', 'importe': '10.00'})
    assert (r.status_code, r.json()) == (409, {'codigo': 'ESTADO', 'mensaje': 'A-01 Rosa Quispe no tiene cuotas pendientes'})
    cbc.generar(cliente, t, '2026-12-05')
    r = cliente.post(URL, headers=cabecera(t), json={'asociado_id': ids['a01'], 'fecha': '2026-12-20', 'medio': 'efectivo', 'importe': '55.01'})
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'el importe supera la deuda de A-01 Rosa Quispe (S/ 55.00)'})
    r = cliente.post(URL, headers=cabecera(t), json={'asociado_id': ids['a01'], 'fecha': '2099-01-01', 'medio': 'efectivo', 'importe': '5.00'})
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'la fecha no puede ser posterior a hoy'})
    r = cliente.post(URL, headers=cabecera(t), json={'asociado_id': ids['a01'], 'fecha': '2026-12-20', 'medio': 'efectivo', 'importe': '55.00'})
    assert (r.status_code, r.json()['asiento_id']) == (201, None)
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM asiento WHERE empresa_id = %s', (e['id'],)) == [(0,)]


def test_asociado_de_otra_empresa_404_y_datos_invalidos(cliente, url_admin_bd):
    otra = empresa(url_admin_bd, edicion='micro')
    ajenos = cbc.junta(cliente, token(cliente, otra['admin']))
    e = empresa(url_admin_bd, edicion='micro')
    t = token(cliente, e['admin'])
    ids = cbc.junta(cliente, t)
    r = cliente.post(URL, headers=cabecera(t), json={'asociado_id': ajenos['a01'], 'fecha': '2026-12-20', 'medio': 'efectivo', 'importe': '5.00'})
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'asociado inexistente'})
    base = {'asociado_id': ids['a01'], 'fecha': '2026-12-20', 'medio': 'efectivo', 'importe': '5.00'}
    for cambio in ({'medio': 'tarjeta'}, {'importe': '0'}, {'importe': '1.001'}, {'asociado_id': 'x'}, {'fecha': '2026/12/20'}, {'extra': 1}, {'importe': None}):
        assert cliente.post(URL, headers=cabecera(t), json={**base, **cambio}).status_code == 422, cambio
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM cbc_cobro WHERE empresa_id IN (%s, %s)', (e['id'], otra['id'])) == [(0,)]


def test_sin_modulo_403_sin_permiso_403_y_sin_token_401(cliente, url_admin_bd):
    cuerpo = {'asociado_id': '00000000-0000-0000-0000-000000000000', 'fecha': '2026-12-20', 'medio': 'efectivo', 'importe': '5.00'}
    r = cliente.post(URL, headers=cabecera(token(cliente, empresa(url_admin_bd)['admin'])), json=cuerpo)
    assert (r.status_code, r.json()) == (403, {'codigo': 'MODULO', 'mensaje': 'la empresa no tiene contratada la microapp Cobranza de cuotas'})
    e = empresa(url_admin_bd, edicion='micro')
    r = cliente.post(URL, headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))), json=cuerpo)
    assert (r.status_code, r.json()['codigo']) == (403, 'NX011')
    assert cliente.post(URL, json=cuerpo).status_code == 401
