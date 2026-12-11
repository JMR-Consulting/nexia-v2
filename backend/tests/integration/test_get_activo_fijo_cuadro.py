from tests.integration.utils import activo_fijo as af
from tests.integration.utils.datos import cabecera, empresa, token, usuario_con_rol

URL = '/api/activo-fijo/cuadro'


def test_cuadro_al_cierre_con_ejercicio_acumulada_valor_neto_y_diferencia_temporal_por_clase(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    v = af.activo(cliente, t, adquisicion='2025-01-10', corte='2026-01', acumulada_inicial='65000.00', tributaria_inicial='78000.00')
    m = af.activo(cliente, t, codigo='MUE-001', descripcion='Escritorios', clase='MUE', placa=None, centro_costo='ADM', costo='12000.00', residual='0',
                  adquisicion='2026-02-10')
    s = af.activo(cliente, t, codigo='TER-001', descripcion='Terreno Lurín', clase='TER', placa=None, centro_costo='ADM', costo='800000.00', residual='0',
                  adquisicion='2026-02-01')
    af.activo(cliente, t, codigo='CMP-001', descripcion='Servidor nuevo', clase='CMP', placa=None, costo='24000', residual='0', adquisicion='2026-05-01')
    af.depreciar(cliente, t, '2026-02')
    af.depreciar(cliente, t, '2026-03')
    r = cliente.get(URL, params={'periodo': '2026-03'}, headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))))
    assert (r.status_code, r.json()) == (200, {'periodo': '2026-03', 'bienes': [
        {'id': m['id'], 'codigo': 'MUE-001', 'descripcion': 'Escritorios', 'clase': 'MUE', 'centro_costo': 'ADM', 'inicio': '2026-02-10', 'costo': '12000.00',
         'residual': '0.00', 'metodo': 'linea_recta', 'estado': 'activo', 'contable_ejercicio': '200.00', 'acumulada': '200.00', 'tributaria_ejercicio': '200.00',
         'tributaria_acumulada': '200.00', 'valor_neto': '11800.00', 'diferencia': '0.00'},
        {'id': s['id'], 'codigo': 'TER-001', 'descripcion': 'Terreno Lurín', 'clase': 'TER', 'centro_costo': 'ADM', 'inicio': '2026-02-01', 'costo': '800000.00',
         'residual': '0.00', 'metodo': None, 'estado': 'activo', 'contable_ejercicio': '0.00', 'acumulada': '0.00', 'tributaria_ejercicio': '0.00',
         'tributaria_acumulada': '0.00', 'valor_neto': '800000.00', 'diferencia': '0.00'},
        {'id': v['id'], 'codigo': 'VEH-001', 'descripcion': 'Camión Volvo FH 460', 'clase': 'VEH', 'centro_costo': 'PRO', 'inicio': '2025-01-10',
         'costo': '360000.00', 'residual': '60000.00', 'metodo': 'linea_recta', 'estado': 'activo', 'contable_ejercicio': '10000.00', 'acumulada': '75000.00',
         'tributaria_ejercicio': '12000.00', 'tributaria_acumulada': '90000.00', 'valor_neto': '285000.00', 'diferencia': '-15000.00'}],
        'clases': [{'clase': 'MUE', 'bienes': 1, 'costo': '12000.00', 'contable_ejercicio': '200.00', 'acumulada': '200.00', 'valor_neto': '11800.00',
                    'tributaria_ejercicio': '200.00', 'tributaria_acumulada': '200.00', 'diferencia': '0.00'},
                   {'clase': 'TER', 'bienes': 1, 'costo': '800000.00', 'contable_ejercicio': '0.00', 'acumulada': '0.00', 'valor_neto': '800000.00',
                    'tributaria_ejercicio': '0.00', 'tributaria_acumulada': '0.00', 'diferencia': '0.00'},
                   {'clase': 'VEH', 'bienes': 1, 'costo': '360000.00', 'contable_ejercicio': '10000.00', 'acumulada': '75000.00', 'valor_neto': '285000.00',
                    'tributaria_ejercicio': '12000.00', 'tributaria_acumulada': '90000.00', 'diferencia': '-15000.00'}],
        'total': {'bienes': 3, 'costo': '1172000.00', 'contable_ejercicio': '10200.00', 'acumulada': '75200.00', 'valor_neto': '1096800.00',
                  'tributaria_ejercicio': '12200.00', 'tributaria_acumulada': '90200.00', 'diferencia': '-15000.00'}})


def test_al_cierre_de_un_periodo_anterior_no_suma_lo_posterior(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    af.activo(cliente, t)
    af.depreciar(cliente, t, '2026-01')
    af.depreciar(cliente, t, '2026-02')
    x = cliente.get(URL, params={'periodo': '2026-01'}, headers=cabecera(t)).json()
    assert (x['total']['acumulada'], x['total']['tributaria_acumulada'], x['total']['valor_neto']) == ('5000.00', '6000.00', '355000.00')


def test_periodo_invalido_422_sin_modulo_403_sin_token_401(cliente, url_admin_bd):
    t = token(cliente, empresa(url_admin_bd)['admin'])
    for params in ({}, {'periodo': '2026-13'}, {'periodo': "2026-01' OR '1'='1"}):
        assert cliente.get(URL, params=params, headers=cabecera(t)).status_code == 422, params
    c = empresa(url_admin_bd, edicion='confeccion')
    assert cliente.get(URL, params={'periodo': '2026-01'}, headers=cabecera(token(cliente, c['admin']))).status_code == 403
    assert cliente.get(URL, params={'periodo': '2026-01'}).status_code == 401
