from tests.integration.utils import transporte as tr
from tests.integration.utils.datos import cabecera, empresa, token


def test_muestra_el_costo_por_km_de_las_unidades_y_el_resultado_de_los_viajes(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    u = tr.flota(url_admin_bd, cliente, e, t)
    v = tr.viaje(cliente, t, u['id'])
    v = tr.cerrar(cliente, t, v['id'], '2026-03-04', '121020.0')
    li = cliente.post('/api/transporte/liquidaciones', json={'periodo': '2026-03'}, headers=cabecera(t)).json()
    r = cliente.get('/api/transporte/liquidaciones/2026-03', headers=cabecera(t))
    assert (r.status_code, r.json()) == (200, {**li, 'viajes': [v], 'flete': '6500.00', 'costo': '0.00', 'margen': '6500.00', 'facturado': '0.00',
                                               'margen_facturado': '0.00', 'km': '1020.0', 'no_absorbido': '0.00'})


def test_mes_sin_liquidar_404_periodo_invalido_422_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    tr.flota(url_admin_bd, cliente, e, t)
    r = cliente.get('/api/transporte/liquidaciones/2026-05', headers=cabecera(t))
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'liquidación de 2026-05 inexistente'})
    assert cliente.get('/api/transporte/liquidaciones/2026-5', headers=cabecera(t)).status_code == 422
    assert cliente.get('/api/transporte/liquidaciones/2026-05').status_code == 401
