import uuid

from tests.integration.utils import tesoreria
from tests.integration.utils.datos import cabecera, empresa, token, usuario_con_rol
from tests.integration.utils.ventas import maestros


def test_muestra_partidas_en_transito_y_del_banco_sin_registrar_con_la_conciliacion_cuadrada(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    bcp = tesoreria.cuenta(url_admin_bd, e, saldo_inicial='1000.00')
    c1 = tesoreria.cobro(cliente, t, m, bcp, '1', '1180.00', '2026-11-03')
    c2 = tesoreria.cobro(cliente, t, m, bcp, '2', '400.00', '2026-11-28')
    x = tesoreria.extracto(cliente, t, bcp, tesoreria.csv_extracto(('04/11/2026', 'ABONO', '', '', '1180.00'), ('30/11/2026', 'ITF', '', '0.06', ''),
                                                                   ('30/11/2026', 'ABONO NO IDENTIFICADO', '', '', '50.00')), '1000.00', '2229.94', '2026-11-01', '2026-11-30')
    r = cliente.get(f"/api/tesoreria/extractos/{x['id']}", headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))))
    b = r.json()
    assert r.status_code == 200
    assert b == {**x, 'conciliadas': 1,
                 'en_transito': [{'id': c2['id'], 'registro': 'COB-2', 'fecha': '2026-11-28', 'operacion': None, 'tercero': 'Cliente S.A.C.', 'comprobante': 'F001-2',
                                  'importe': '400.00'}],
                 'resumen': {'saldo_banco': '2229.94', 'banco_sin_registrar': '49.94', 'saldo_banco_ajustado': '2180.00', 'saldo_libros': '2580.00',
                             'en_transito': '400.00', 'saldo_libros_ajustado': '2180.00', 'diferencia': '0.00'}}
    assert [(l['linea'], l['movimiento_id']) for l in b['lineas']] == [(1, c1['id']), (2, None), (3, None)]


def test_extracto_de_otra_empresa_o_inexistente_404(cliente, url_admin_bd):
    a = empresa(url_admin_bd)
    b = empresa(url_admin_bd)
    x = tesoreria.extracto(cliente, token(cliente, b['admin']), tesoreria.cuenta(url_admin_bd, b), tesoreria.csv_extracto(('05/11/2026', 'X', '', '', '1.00')),
                           '0', '1.00', '2026-11-01', '2026-11-30')
    t = token(cliente, a['admin'])
    for i in (x['id'], str(uuid.uuid4())):
        r = cliente.get(f'/api/tesoreria/extractos/{i}', headers=cabecera(t))
        assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'extracto inexistente'})


def test_uuid_invalido_422_y_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.get("/api/tesoreria/extractos/1' OR '1'='1", headers=cabecera(token(cliente, e['admin'])))
    assert (r.status_code, r.json()['detalle'][0]['campo']) == (422, 'extracto_id')
    r = cliente.get(f'/api/tesoreria/extractos/{uuid.uuid4()}')
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
