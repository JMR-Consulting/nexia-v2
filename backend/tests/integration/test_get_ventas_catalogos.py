from tests.integration.utils.datos import cabecera, empresa, token, usuario_con_rol


def test_devuelve_tipos_afectaciones_motivos_y_detracciones_vigentes(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.get('/api/ventas/catalogos', params={'fecha': '2026-11-27'}, headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))))
    c = r.json()
    assert r.status_code == 200
    assert c['tipos'] == [{'codigo': '01', 'descripcion': 'Factura'}, {'codigo': '03', 'descripcion': 'Boleta de venta'},
                          {'codigo': '07', 'descripcion': 'Nota de crédito'}, {'codigo': '08', 'descripcion': 'Nota de débito'}]
    assert [x['codigo'] for x in c['afectaciones']] == ['10', '20', '30', '40']
    assert [x['codigo'] for x in c['motivos_nota_credito']] == ['01', '02', '04', '05', '06', '07', '08', '09']
    assert [x['codigo'] for x in c['motivos_nota_debito']] == ['01', '02', '03']
    assert [(x['codigo'], x['tasa']) for x in c['detracciones']][:3] == [('011', '0.1000'), ('012', '0.1200'), ('019', '0.1000')]
    assert set(c) == {'tipos', 'afectaciones', 'motivos_nota_credito', 'motivos_nota_debito', 'detracciones'}


def test_fecha_invalida_responde_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.get('/api/ventas/catalogos', params={'fecha': '<b>hoy</b>'}, headers=cabecera(token(cliente, e['admin'])))
    assert (r.status_code, r.json()['codigo']) == (422, 'DATOS')


def test_sin_token_responde_401(cliente):
    r = cliente.get('/api/ventas/catalogos')
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
