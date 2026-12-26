"""POST /api/cobranza-cuotas/cobros/{id}/anulacion: anula el cobro con su motivo, revierte el asiento y devuelve la deuda (D-260)."""
from tests.integration.utils import cobranza_cuotas as cbc
from tests.integration.utils.compras import lineas_asiento
from tests.integration.utils.datos import (
    cabecera,
    ejecutar,
    empresa,
    token,
    usuario_con_rol,
)

URL = '/api/cobranza-cuotas/cobros/{}/anulacion'


def test_anula_revierte_el_asiento_y_la_deuda_vuelve(cliente, url_admin_bd):
    e = empresa(url_admin_bd, edicion='enterprise')
    t = token(cliente, e['admin'])
    ids = cbc.junta(cliente, t)
    cbc.generar(cliente, t, '2026-12-05')
    c = cbc.cobrar(cliente, t, ids['a01'], '55.00', medio='plin')
    otro = cbc.cobrar(cliente, t, ids['a02'], '40.00')
    r = cliente.post(URL.format(c['id']), headers=cabecera(t), json={'motivo': 'Pagó otro puesto'})
    a = r.json()
    assert r.status_code == 200
    assert (a['anulado'], a['motivo_anulacion'], a['asiento_id']) == (True, 'Pagó otro puesto', c['asiento_id'])
    assert lineas_asiento(url_admin_bd, a['asiento_anulacion_id']) == [('759101', '55.00', '0.00', None), ('104101', '0.00', '55.00', None)]
    assert ejecutar(url_admin_bd, 'SELECT sum(pagado)::text FROM cbc_cargo WHERE asociado_id = %s', (ids['a01'],)) == [('0.00',)]
    assert ejecutar(url_admin_bd, 'SELECT sum(pagado)::text FROM cbc_cargo WHERE asociado_id = %s', (ids['a02'],)) == [('40.00',)]
    assert ejecutar(url_admin_bd, 'SELECT estado FROM documento WHERE id = %s', (c['id'],)) == [('anulado',)]
    assert otro['anulado'] is False


def test_ya_anulado_de_otra_empresa_y_motivo_invalido(cliente, url_admin_bd):
    e = empresa(url_admin_bd, edicion='micro')
    t = token(cliente, e['admin'])
    ids = cbc.junta(cliente, t)
    cbc.generar(cliente, t, '2026-12-05')
    c = cbc.cobrar(cliente, t, ids['a01'], '20.00')
    assert cliente.post(URL.format(c['id']), headers=cabecera(t), json={'motivo': 'Error de anotación'}).status_code == 200
    r = cliente.post(URL.format(c['id']), headers=cabecera(t), json={'motivo': 'Error de anotación'})
    assert (r.status_code, r.json()) == (409, {'codigo': 'ESTADO', 'mensaje': f"el cobro {c['registro']} ya está anulado"})
    d = cbc.cobrar(cliente, t, ids['a01'], '20.00')
    t2 = token(cliente, empresa(url_admin_bd, edicion='micro')['admin'])
    r = cliente.post(URL.format(d['id']), headers=cabecera(t2), json={'motivo': 'Error de anotación'})
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'cobro inexistente'})
    for cuerpo in ({'motivo': 'abc'}, {}, {'motivo': 'x' * 201}, {'motivo': 'Error de anotación', 'extra': 1}):
        assert cliente.post(URL.format(d['id']), headers=cabecera(t), json=cuerpo).status_code == 422, cuerpo
    assert ejecutar(url_admin_bd, 'SELECT anulado FROM cbc_cobro WHERE documento_id = %s', (d['id'],)) == [(False,)]


def test_sin_permiso_sin_modulo_y_sin_token(cliente, url_admin_bd):
    e = empresa(url_admin_bd, edicion='micro')
    t = token(cliente, e['admin'])
    ids = cbc.junta(cliente, t)
    cbc.generar(cliente, t, '2026-12-05')
    c = cbc.cobrar(cliente, t, ids['a01'], '20.00')
    r = cliente.post(URL.format(c['id']), headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))), json={'motivo': 'Error de anotación'})
    assert (r.status_code, r.json()['codigo']) == (403, 'NX011')
    r = cliente.post(URL.format(c['id']), headers=cabecera(token(cliente, empresa(url_admin_bd)['admin'])), json={'motivo': 'Error de anotación'})
    assert (r.status_code, r.json()['codigo']) == (403, 'MODULO')
    assert cliente.post(URL.format(c['id']), json={'motivo': 'Error de anotación'}).status_code == 401
