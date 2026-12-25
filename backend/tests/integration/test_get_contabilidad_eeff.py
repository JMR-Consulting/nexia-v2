from app.contabilidad import eeff
from tests.integration.utils.contable import balance_simple
from tests.integration.utils.datos import cabecera, empresa, token, usuario_con_rol

URL = '/api/contabilidad/eeff'


def _esperado(catalogo, valores: dict) -> list[dict]:
    return [{'codigo': c, 'nombre': n, 'total': k is not None, 'importe': valores.get(c, '0.00')} for c, n, k in catalogo]


def test_estado_de_situacion_y_de_resultados_a_la_fecha(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    balance_simple(cliente, url_admin_bd, t, e['id'])
    r = cliente.get(URL, params={'fecha': '2026-12-31'}, headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))))
    # el sobregiro de la 104101 va a otros pasivos financieros; la ganancia del ejercicio (1000 - 300) entra a resultados acumulados
    assert (r.status_code, r.json()) == (200, {
        'fecha': '2026-12-31', 'resultado_ejercicio': '700.00', 'sin_rubro': [], 'cuadra': True,
        'situacion': _esperado(eeff.SITUACION, {'1D0109': '500.00', '1D0103': '1180.00', '1D0121': '1180.00', '1D0118': '1680.00', '1D01ST': '1680.00',
                                                '1D020T': '1680.00', '1D0309': '300.00', '1D0304': '180.00', '1D0316': '180.00', '1D0315': '480.00',
                                                '1D03ST': '480.00', '1D040T': '480.00', '1D0701': '500.00', '1D0707': '700.00', '1D07ST': '1200.00', '1D070T': '1680.00'}),
        'resultados': _esperado(eeff.RESULTADOS, {'2D01ST': '1000.00', '2D02ST': '1000.00', '2D0301': '-300.00', '2D03ST': '700.00', '2D04ST': '700.00',
                                                  '2D0503': '700.00', '2D07ST': '700.00'})})
    # a una fecha anterior al gasto y al aporte
    r = cliente.get(URL, params={'fecha': '2026-11-10'}, headers=cabecera(t))
    x = r.json()
    assert (r.status_code, x['resultado_ejercicio'], x['cuadra'], [y['importe'] for y in x['situacion'] if y['codigo'] in ('1D020T', '1D070T')]) == (
        200, '1000.00', True, ['1180.00', '1180.00'])


def test_otra_empresa_no_ve_los_saldos(cliente, url_admin_bd):
    a = empresa(url_admin_bd)
    balance_simple(cliente, url_admin_bd, token(cliente, a['admin']), a['id'])
    b = empresa(url_admin_bd)
    r = cliente.get(URL, params={'fecha': '2026-12-31'}, headers=cabecera(token(cliente, b['admin'])))
    assert (r.status_code, r.json()['resultado_ejercicio'], {y['importe'] for y in r.json()['situacion']}) == (200, '0.00', {'0.00'})


def test_fecha_invalida_422_sin_modulo_403_y_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    r = cliente.get(URL, params={'fecha': '2026-02-30'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'la fecha del balance no existe'})
    r = cliente.get(URL, params={'fecha': "2026-12-31' OR '1'='1"}, headers=cabecera(t))
    assert (r.status_code, r.json()['detalle'][0]['campo']) == (422, 'fecha')
    r = cliente.get(URL, headers=cabecera(t))
    assert (r.status_code, r.json()['detalle'][0]['campo']) == (422, 'fecha')
    f = empresa(url_admin_bd, edicion='confeccion')
    r = cliente.get(URL, params={'fecha': '2026-12-31'}, headers=cabecera(token(cliente, f['admin'])))
    assert (r.status_code, r.json()) == (403, {'codigo': 'MODULO', 'mensaje': 'la empresa no tiene contratado el módulo Contabilidad'})
    r = cliente.get(URL, params={'fecha': '2026-12-31'})
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
