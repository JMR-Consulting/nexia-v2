"""D-013 y fase 4: la edición Confección opera sola (sin Contabilidad, Compras, Ventas ni Almacén): orden, recepción,
cupones y destajo, sin generar asientos."""
from tests.integration.utils import confeccion
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token


def test_un_taller_opera_con_la_edicion_confeccion_sola(cliente, url_admin_bd):
    e = empresa(url_admin_bd, edicion='confeccion')
    t = token(cliente, e['admin'])
    o = confeccion.recibida(cliente, url_admin_bd, e, t)
    confeccion.operario(url_admin_bd, e, 1, 'Ana')
    r = cliente.post('/api/confeccion/cupones', headers=cabecera(t), json={'ficha': 1, 'codigo': '0001001015', 'fecha': '2026-11-30'})
    d = cliente.get('/api/confeccion/destajo', params={'desde': '2026-11-30', 'hasta': '2026-12-05'}, headers=cabecera(t)).json()
    assert (o['registro'], r.status_code, d['total']) == ('OSC-1', 201, '7.20')
    assert ejecutar(url_admin_bd, "SELECT string_agg(modulo, ',') FROM modulo_empresa WHERE empresa_id = %s AND estado = 'activo'", (e['id'],)) == [('confeccion',)]
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM asiento WHERE empresa_id = %s', (e['id'],)) == [(0,)]
