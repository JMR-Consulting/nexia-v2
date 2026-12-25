from tests.integration.utils.contable import balance_simple
from tests.integration.utils.datos import cabecera, empresa, token

URL = '/api/contabilidad/eeff/complementarios'


def test_flujos_patrimonio_e_integrales_cuadran_con_los_asientos(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    balance_simple(cliente, url_admin_bd, t, e['id'])
    r = cliente.get(URL, headers=cabecera(t), params={'fecha': '2026-12-31'})
    b = r.json()
    v = lambda clave: {x['codigo']: x['importe'] for x in b[clave] if x['importe'] != '0.00'}
    assert (r.status_code, sorted(b), b['fecha'], b['cuadra']) == (200, ['cambios_patrimonio', 'cuadra', 'fecha', 'flujo_directo', 'flujo_indirecto',
                                                                         'resultados_integrales'], '2026-12-31', True)
    # el gasto pagado desde el banco sale a proveedores y el aporte de capital entra como emisión de acciones
    assert v('flujo_directo') == {'3D0109': '-300.00', '3D0121': '-300.00', '3D01ST': '-300.00', '3D0327': '500.00', '3D03ST': '500.00',
                                  '3D0401': '200.00', '3D0405': '200.00', '3D04ST': '200.00'}
    assert v('flujo_indirecto') == {'3D05ST': '700.00', '3D0835': '-1180.00', '3D0833': '180.00', '3D0830': '-1000.00', '3D0121': '-300.00',
                                    '3D01ST': '-300.00', '3D0327': '500.00', '3D03ST': '500.00', '3D0401': '200.00', '3D0405': '200.00', '3D04ST': '200.00'}
    assert v('resultados_integrales') == {'5D0101': '700.00', '5D04ST': '700.00'}
    assert b['flujo_directo'][0] == {'codigo': '3D0101', 'nombre': 'Venta de Bienes y Prestación de Servicios', 'total': False, 'importe': '0.00'}
    assert b['cambios_patrimonio'][-1] == {'codigo': '4D02ST', 'nombre': 'Saldos al 31 de diciembre', 'capital': '500.00', 'acciones_inversion': '0.00',
                                           'capital_adicional': '0.00', 'resultados_no_realizados': '0.00', 'reservas_legales': '0.00', 'otras_reservas': '0.00',
                                           'resultados_acumulados': '0.00', 'diferencias_conversion': '0.00', 'ajustes_patrimonio': '0.00',
                                           'resultado_ejercicio': '700.00', 'excedente_revaluacion': '0.00', 'total': '1200.00'}
    # otra empresa no ve los asientos
    otra = cliente.get(URL, headers=cabecera(token(cliente, empresa(url_admin_bd)['admin'])), params={'fecha': '2026-12-31'}).json()
    assert {x['codigo']: x['importe'] for x in otra['flujo_directo'] if x['importe'] != '0.00'} == {}


def test_fecha_invalida_422_y_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    assert cliente.get(URL, headers=cabecera(t), params={'fecha': '2026-02-30'}).status_code == 422
    assert cliente.get(URL, headers=cabecera(t), params={'fecha': "2026' OR '1'='1"}).status_code == 422
    r = cliente.get(URL, params={'fecha': '2026-12-31'})
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
