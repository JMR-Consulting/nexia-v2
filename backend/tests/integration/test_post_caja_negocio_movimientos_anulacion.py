"""POST /api/caja-negocio/movimientos/{id}/anulacion: anula una venta o un gasto con su motivo; la venta revierte su asiento (D-259)."""
from tests.integration.utils import caja_negocio
from tests.integration.utils.compras import lineas_asiento
from tests.integration.utils.datos import (
    cabecera,
    ejecutar,
    empresa,
    token,
    usuario_con_rol,
)

URL = '/api/caja-negocio/movimientos/{}/anulacion'


def test_anula_la_venta_con_asiento_espejo_y_el_gasto_sin_asiento(cliente, url_admin_bd):
    e = empresa(url_admin_bd, edicion='enterprise')
    t = token(cliente, e['admin'])
    ids = caja_negocio.negocio(cliente, t)
    v = caja_negocio.anotar(cliente, t, ids['corte'], '2026-12-20', medio='yape')
    otra = caja_negocio.anotar(cliente, t, ids['corte'], '2026-12-20')
    r = cliente.post(URL.format(v['id']), headers=cabecera(t), json={'motivo': 'Se anotó dos veces'})
    m = r.json()
    assert r.status_code == 200
    assert {k: m[k] for k in ('anulado', 'motivo_anulacion', 'asiento_id')} == {'anulado': True, 'motivo_anulacion': 'Se anotó dos veces', 'asiento_id': v['asiento_id']}
    assert lineas_asiento(url_admin_bd, m['asiento_anulacion_id']) == [('703203', '25.00', '0.00', None), ('104101', '0.00', '25.00', None)]
    assert ejecutar(url_admin_bd, """SELECT d.estado FROM documento d WHERE d.id = %s""", (v['id'],)) == [('anulado',)]
    g = caja_negocio.anotar(cliente, t, ids['luz'], '2026-12-20', importe='40.00')
    r = cliente.post(URL.format(g['id']), headers=cabecera(t), json={'motivo': 'Era de otro día'})
    assert (r.status_code, r.json()['anulado'], r.json()['asiento_anulacion_id']) == (200, True, None)
    # la otra venta del día no cambia
    assert ejecutar(url_admin_bd, 'SELECT anulado FROM cjn_movimiento WHERE documento_id = %s', (otra['id'],)) == [(False,)]
    dia = cliente.get('/api/caja-negocio/dia', headers=cabecera(t), params={'fecha': '2026-12-20'}).json()
    assert (dia['ventas'], dia['gastos'], dia['numero_ventas']) == ('25.00', '0.00', 1)


def test_ya_anulado_dia_cerrado_e_inexistente(cliente, url_admin_bd):
    e = empresa(url_admin_bd, edicion='micro')
    t = token(cliente, e['admin'])
    ids = caja_negocio.negocio(cliente, t)
    v = caja_negocio.anotar(cliente, t, ids['corte'], '2026-12-18')
    assert cliente.post(URL.format(v['id']), headers=cabecera(t), json={'motivo': 'Error de anotación'}).status_code == 200
    r = cliente.post(URL.format(v['id']), headers=cabecera(t), json={'motivo': 'Error de anotación'})
    assert (r.status_code, r.json()) == (409, {'codigo': 'ESTADO', 'mensaje': f"el movimiento {v['registro']} ya está anulado"})
    w = caja_negocio.anotar(cliente, t, ids['corte'], '2026-12-17')
    cliente.post('/api/caja-negocio/cierres', headers=cabecera(t), json={'fecha': '2026-12-17', 'efectivo_contado': '25.00'})
    r = cliente.post(URL.format(w['id']), headers=cabecera(t), json={'motivo': 'Error de anotación'})
    assert (r.status_code, r.json()) == (409, {'codigo': 'ESTADO', 'mensaje': 'la caja del 2026-12-17 ya está cerrada'})
    otra = empresa(url_admin_bd, edicion='micro')
    t2 = token(cliente, otra['admin'])
    r = cliente.post(URL.format(w['id']), headers=cabecera(t2), json={'motivo': 'Error de anotación'})
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'movimiento inexistente'})
    assert ejecutar(url_admin_bd, 'SELECT anulado FROM cjn_movimiento WHERE documento_id = %s', (w['id'],)) == [(False,)]


def test_motivo_invalido_422_sin_permiso_403_y_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd, edicion='micro')
    t = token(cliente, e['admin'])
    ids = caja_negocio.negocio(cliente, t)
    v = caja_negocio.anotar(cliente, t, ids['corte'], '2026-12-20')
    for cuerpo in ({'motivo': 'abc'}, {'motivo': 'x' * 201}, {}, {'motivo': 'Error de anotación', 'extra': 1}):
        assert cliente.post(URL.format(v['id']), headers=cabecera(t), json=cuerpo).status_code == 422, cuerpo
    assert cliente.post(URL.format('no-es-uuid'), headers=cabecera(t), json={'motivo': 'Error de anotación'}).status_code == 422
    r = cliente.post(URL.format(v['id']), headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))), json={'motivo': 'Error de anotación'})
    assert (r.status_code, r.json()['codigo']) == (403, 'NX011')
    r = cliente.post(URL.format(v['id']), headers=cabecera(token(cliente, empresa(url_admin_bd)['admin'])), json={'motivo': 'Error de anotación'})
    assert (r.status_code, r.json()['codigo']) == (403, 'MODULO')
    assert cliente.post(URL.format(v['id']), json={'motivo': 'Error de anotación'}).status_code == 401
    assert ejecutar(url_admin_bd, 'SELECT anulado FROM cjn_movimiento WHERE documento_id = %s', (v['id'],)) == [(False,)]
