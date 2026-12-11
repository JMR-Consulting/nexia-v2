import uuid

from tests.integration.utils import transporte as tr
from tests.integration.utils.compras import maestros
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol


def test_anula_el_viaje_en_ruta_y_cancela_su_objeto_de_costo(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    u = tr.flota(url_admin_bd, cliente, e, t)
    v = tr.viaje(cliente, t, u['id'])
    r = cliente.post(f"/api/transporte/viajes/{v['id']}/anulacion", headers=cabecera(t))
    assert (r.status_code, r.json()) == (200, {**v, 'estado': 'anulado'})
    assert ejecutar(url_admin_bd, """SELECT d.estado, o.estado FROM trp_viaje v JOIN documento d ON d.id = v.documento_id JOIN objeto_costo o ON o.id = v.objeto_costo_id
                                     WHERE v.documento_id = %s""", (v['id'],)) == [('anulado', 'cancelado')]
    # la unidad queda libre para otro viaje
    assert tr.viaje(cliente, t, u['id'])['registro'] == 'VTR-2'


def test_no_anula_el_cerrado_ni_el_que_tiene_costos(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    u = tr.flota(url_admin_bd, cliente, e, t)
    v = tr.viaje(cliente, t, u['id'])
    tr.cerrar(cliente, t, v['id'], '2026-03-04', '121020.0')
    r = cliente.post(f"/api/transporte/viajes/{v['id']}/anulacion", headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'ESTADO', 'mensaje': 'solo se anula un viaje en ruta: el VTR-1 está cerrado'})
    w = tr.viaje(cliente, t, u['id'], salida='2026-03-10', odometro_salida='121020.0')
    m = maestros(url_admin_bd, e)
    assert cliente.post('/api/compras', headers=cabecera(t), json={'tipo': '01', 'proveedor_id': m['proveedor'], 'serie': 'F001', 'numero': '9', 'fecha_emision': '2026-03-11',
                        'lineas': [{'item_id': m['servicio'], 'cantidad': '1', 'base': '120.00', 'centro_costo': 'PRO', 'objeto_id': w['objeto_id']}]}).status_code == 201
    r = cliente.post(f"/api/transporte/viajes/{w['id']}/anulacion", headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'ESTADO', 'mensaje': 'el viaje VTR-2 tiene costos cargados (S/ 120.00): anule primero esos comprobantes o vales'})
    assert ejecutar(url_admin_bd, 'SELECT estado FROM trp_viaje WHERE empresa_id = %s ORDER BY salida', (e['id'],)) == [('cerrado',), ('en_ruta',)]


def test_inexistente_404_id_invalido_422_consulta_403_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    v = tr.viaje(cliente, t, tr.flota(url_admin_bd, cliente, e, t)['id'])
    r = cliente.post(f'/api/transporte/viajes/{uuid.uuid4()}/anulacion', headers=cabecera(t))
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'viaje inexistente'})
    assert cliente.post('/api/transporte/viajes/xyz/anulacion', headers=cabecera(t)).status_code == 422
    r = cliente.post(f"/api/transporte/viajes/{v['id']}/anulacion", headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))))
    assert r.status_code == 403
    assert cliente.post(f"/api/transporte/viajes/{v['id']}/anulacion").status_code == 401
    assert ejecutar(url_admin_bd, 'SELECT estado FROM trp_viaje WHERE documento_id = %s', (v['id'],)) == [('en_ruta',)]
