"""POST /api/caja-negocio/cierres: cierra la caja del día con el efectivo contado; el día cerrado no admite movimientos (D-259)."""
from tests.integration.utils import caja_negocio
from tests.integration.utils.datos import (
    cabecera,
    ejecutar,
    empresa,
    token,
    usuario_con_rol,
)

URL = '/api/caja-negocio/cierres'


def test_cierra_con_lo_esperado_lo_contado_y_la_diferencia(cliente, url_admin_bd):
    e = empresa(url_admin_bd, edicion='micro')
    t = token(cliente, e['admin'])
    ids = caja_negocio.negocio(cliente, t)
    caja_negocio.anotar(cliente, t, ids['corte'], '2026-12-20')
    caja_negocio.anotar(cliente, t, ids['corte'], '2026-12-20')
    caja_negocio.anotar(cliente, t, ids['luz'], '2026-12-20', importe='8.00')
    r = cliente.post(URL, headers=cabecera(t), json={'fecha': '2026-12-20', 'efectivo_contado': '40.00'})
    c = r.json()
    nombre = ejecutar(url_admin_bd, 'SELECT nombre FROM usuario WHERE correo = %s', (e['admin'],))[0][0]
    assert r.status_code == 201
    assert {k: v for k, v in c['cierre'].items() if k != 'cerrado_en'} == {'fecha': '2026-12-20', 'efectivo_esperado': '42.00', 'efectivo_contado': '40.00',
                                                                         'diferencia': '-2.00', 'cerrado_por': nombre}
    assert (c['ventas'], c['gastos'], c['quedo'], c['efectivo_esperado']) == ('50.00', '8.00', '42.00', '42.00')
    r = cliente.post(URL, headers=cabecera(t), json={'fecha': '2026-12-20', 'efectivo_contado': '42.00'})
    assert (r.status_code, r.json()) == (409, {'codigo': 'ESTADO', 'mensaje': 'la caja del 2026-12-20 ya está cerrada'})
    assert ejecutar(url_admin_bd, 'SELECT efectivo_contado::text FROM cjn_cierre WHERE empresa_id = %s', (e['id'],)) == [('40.00',)]


def test_datos_invalidos_fecha_futura_sin_permiso_y_sin_token(cliente, url_admin_bd):
    e = empresa(url_admin_bd, edicion='micro')
    t = token(cliente, e['admin'])
    for cuerpo in ({'fecha': '2026-12-20', 'efectivo_contado': '-1.00'}, {'fecha': '2026-12-20'}, {'fecha': 'hoy', 'efectivo_contado': '1.00'},
                   {'fecha': '2026-12-20', 'efectivo_contado': '1.001'}, {'fecha': '2026-12-20', 'efectivo_contado': '1.00', 'extra': 1}):
        assert cliente.post(URL, headers=cabecera(t), json=cuerpo).status_code == 422, cuerpo
    r = cliente.post(URL, headers=cabecera(t), json={'fecha': '2099-12-20', 'efectivo_contado': '0.00'})
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'la fecha no puede ser posterior a hoy'})
    r = cliente.post(URL, headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))), json={'fecha': '2026-12-20', 'efectivo_contado': '0.00'})
    assert (r.status_code, r.json()['codigo']) == (403, 'NX011')
    assert cliente.post(URL, json={'fecha': '2026-12-20', 'efectivo_contado': '0.00'}).status_code == 401
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM cjn_cierre WHERE empresa_id = %s', (e['id'],)) == [(0,)]
