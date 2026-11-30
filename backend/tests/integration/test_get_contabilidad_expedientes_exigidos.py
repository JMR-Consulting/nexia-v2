from tests.integration.utils.datos import cabecera, empresa, token, usuario_con_rol


def test_lo_exigido_por_omision_a_una_empresa_nueva(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.get('/api/contabilidad/expedientes/exigidos', headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))))
    assert (r.status_code, r.json()) == (200, [{'lado': 'compra', 'tipo': '01', 'clase': 'orden_compra'}, {'lado': 'compra', 'tipo': '01', 'clase': 'guia_remitente'},
                                               {'lado': 'compra', 'tipo': '01', 'clase': 'constancia_pago'}, {'lado': 'compra', 'tipo': '02', 'clase': 'conformidad'},
                                               {'lado': 'venta', 'tipo': '01', 'clase': 'orden_compra'}, {'lado': 'venta', 'tipo': '01', 'clase': 'guia_remitente'}])


def test_sin_token_401(cliente, url_admin_bd):
    assert cliente.get('/api/contabilidad/expedientes/exigidos').status_code == 401
