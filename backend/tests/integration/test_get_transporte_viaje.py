import uuid

from tests.integration.utils import transporte as tr
from tests.integration.utils.compras import maestros
from tests.integration.utils.datos import cabecera, empresa, token


def test_muestra_el_costo_directo_cargado_por_compras_y_el_margen(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    u = tr.flota(url_admin_bd, cliente, e, t)
    v = tr.viaje(cliente, t, u['id'])
    m = maestros(url_admin_bd, e)
    r = cliente.post('/api/compras', headers=cabecera(t), json={'tipo': '01', 'proveedor_id': m['proveedor'], 'serie': 'F001', 'numero': '7', 'fecha_emision': '2026-03-03',
                     'lineas': [{'item_id': m['servicio'], 'cantidad': '1', 'base': '450.00', 'centro_costo': 'PRO', 'objeto_id': v['objeto_id']}]})
    assert r.status_code == 201
    tr.cerrar(cliente, t, v['id'], '2026-03-04', '121020.0')
    r = cliente.get(f"/api/transporte/viajes/{v['id']}", headers=cabecera(t))
    # 450.00 / 1,020 km = 0.4412 por km; / (1,020 km × 28 t) = 0.0158 por t-km
    assert (r.status_code, r.json()) == (200, {**v, 'estado': 'cerrado', 'llegada': '2026-03-04', 'odometro_llegada': '121020.0', 'km': '1020.0', 'costo_directo': '450.00',
                                               'costo_total': '450.00', 'margen': '6050.00', 'costo_km': '0.4412', 'costo_tkm': '0.0158'})


def test_inexistente_o_de_otra_empresa_404_id_invalido_422_sin_token_401(cliente, url_admin_bd):
    e, f = empresa(url_admin_bd), empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    v = tr.viaje(cliente, t, tr.flota(url_admin_bd, cliente, e, t)['id'])
    r = cliente.get(f'/api/transporte/viajes/{uuid.uuid4()}', headers=cabecera(t))
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'viaje inexistente'})
    tr.activar(url_admin_bd, f)
    r = cliente.get(f"/api/transporte/viajes/{v['id']}", headers=cabecera(token(cliente, f['admin'])))
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'viaje inexistente'})
    assert cliente.get('/api/transporte/viajes/1 OR 1=1', headers=cabecera(t)).status_code == 422
    assert cliente.get(f"/api/transporte/viajes/{v['id']}").status_code == 401
