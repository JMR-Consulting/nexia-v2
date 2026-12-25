from app.contabilidad import eeff
from tests.integration.utils.datos import cabecera, empresa, token


def test_la_empresa_nace_con_la_asignacion_por_defecto_del_pcge(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.get('/api/contabilidad/eeff/rubros', headers=cabecera(token(cliente, e['admin'])))
    esperado = sorted(({'prefijo': p, 'codigo': c, 'codigo_contrario': k, 'nombre': eeff.NOMBRES[c]} for p, c, k in eeff.RUBROS_PCGE), key=lambda x: x['prefijo'])
    assert (r.status_code, r.json()) == (200, esperado)
    assert r.json()[:3] == [{'prefijo': '10', 'codigo': '1D0109', 'codigo_contrario': '1D0309', 'nombre': 'Efectivo y Equivalentes al Efectivo'},
                            {'prefijo': '11', 'codigo': '1D0114', 'codigo_contrario': None, 'nombre': 'Otros Activos Financieros'},
                            {'prefijo': '12', 'codigo': '1D0103', 'codigo_contrario': '1D0314', 'nombre': 'Cuentas por Cobrar Comerciales (neto)'}]


def test_sin_token_responde_401(cliente):
    r = cliente.get('/api/contabilidad/eeff/rubros')
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
