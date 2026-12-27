"""POST /api/mi-puesto/cierres/{id}/anulacion: anula el cierre del día con su motivo y su asiento espejo (D-264)."""
from tests.integration.utils import mi_puesto
from tests.integration.utils.compras import lineas_asiento
from tests.integration.utils.datos import (
    cabecera,
    ejecutar,
    empresa,
    token,
    usuario_con_rol,
)

URL = '/api/mi-puesto/cierres/{}/anulacion'


def test_anula_con_motivo_y_asiento_espejo(cliente, url_admin_bd):
    e = empresa(url_admin_bd, edicion='enterprise')
    t = token(cliente, e['admin'])
    mi_puesto.puesto(cliente, t, 'frutas')
    c = mi_puesto.cerrar(cliente, t, '2026-12-20', efectivo='200', billetera='50', compras='150')
    otro = mi_puesto.cerrar(cliente, t, '2026-12-21', efectivo='90')
    r = cliente.post(URL.format(c['id']), headers=cabecera(t), json={'motivo': 'Se anotó en el día equivocado'})
    assert (r.status_code, r.json()) == (200, {**c, 'anulado': True, 'motivo_anulacion': 'Se anotó en el día equivocado'})
    espejo = ejecutar(url_admin_bd, """SELECT a.id::text FROM asiento a JOIN evento v ON v.id = a.evento_id
                                       WHERE v.documento_id = %s AND v.tipo = 'mi_puesto.cierre_anulado'""", (c['id'],))[0][0]
    assert lineas_asiento(url_admin_bd, espejo) == [('701201', '250.00', '0.00', None), ('101101', '0.00', '200.00', None), ('104101', '0.00', '50.00', None)]
    # el otro día no cambia y el día anulado se puede volver a cerrar
    assert ejecutar(url_admin_bd, 'SELECT anulado FROM mpt_cierre WHERE documento_id = %s', (otro['id'],)) == [(False,)]
    assert mi_puesto.cerrar(cliente, t, '2026-12-20', efectivo='200')['anulado'] is False
    r = cliente.post(URL.format(c['id']), headers=cabecera(t), json={'motivo': 'Otra vez'})
    assert (r.status_code, r.json()) == (409, {'codigo': 'ESTADO', 'mensaje': f"el cierre {c['registro']} ya está anulado"})


def test_inexistente_de_otra_empresa_y_motivo_corto(cliente, url_admin_bd):
    t = token(cliente, empresa(url_admin_bd, edicion='micro')['admin'])
    mi_puesto.puesto(cliente, t, 'bazar')
    c = mi_puesto.cerrar(cliente, t, '2026-12-20', efectivo='10')
    r = cliente.post(URL.format(c['id']), headers=cabecera(t), json={'motivo': 'no'})
    assert (r.status_code, r.json()['detalle'][0]['campo']) == (422, 'motivo')
    otra = token(cliente, empresa(url_admin_bd, edicion='micro')['admin'])
    r = cliente.post(URL.format(c['id']), headers=cabecera(otra), json={'motivo': 'De otra empresa'})
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'cierre inexistente'})
    assert cliente.post(URL.format('no-uuid'), headers=cabecera(t), json={'motivo': 'Prueba de uuid'}).status_code == 422


def test_sin_permiso_y_sin_token(cliente, url_admin_bd):
    e = empresa(url_admin_bd, edicion='micro')
    t = token(cliente, e['admin'])
    mi_puesto.puesto(cliente, t, 'bazar')
    c = mi_puesto.cerrar(cliente, t, '2026-12-20', efectivo='10')
    r = cliente.post(URL.format(c['id']), headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))), json={'motivo': 'Sin permiso'})
    assert (r.status_code, r.json()['codigo']) == (403, 'NX011')
    assert cliente.post(URL.format(c['id']), json={'motivo': 'Sin token'}).status_code == 401
