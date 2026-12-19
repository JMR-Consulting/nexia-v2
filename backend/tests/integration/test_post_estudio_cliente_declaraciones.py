import uuid

from tests.integration.utils import estudio
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol


def test_registra_la_presentacion_y_la_marca_fuera_de_plazo_si_es_posterior_al_vencimiento(cliente, url_admin_bd):
    e = empresa(url_admin_bd, es_estudio=True)
    t = token(cliente, e['admin'])
    a = estudio.cliente(cliente, t, estudio.RUC[0], 'Alfa S.A.C.')
    url = f"/api/estudio/clientes/{a['id']}/declaraciones"
    # RUC terminado en 0: el periodo octubre 2026 vence el 16/11/2026
    r = cliente.post(url, headers=cabecera(t), json={'obligacion': 'igv_renta', 'periodo': '2026-10', 'presentada': '2026-11-16', 'numero_orden': '750123456', 'pagado': '1520.00'})
    assert (r.status_code, r.json()) == (201, {'cliente_id': a['id'], 'obligacion': 'igv_renta', 'periodo': '2026-10', 'presentada': '2026-11-16', 'numero_orden': '750123456',
                                               'pagado': '1520.00', 'vence': '2026-11-16', 'estado': 'presentada'})
    r = cliente.post(url, headers=cabecera(t), json={'obligacion': 'plame', 'periodo': '2026-10', 'presentada': '2026-11-17', 'numero_orden': '750123457', 'pagado': '0'})
    assert (r.status_code, r.json()['estado']) == (201, 'presentada_tarde')
    uid = ejecutar(url_admin_bd, 'SELECT id::text FROM usuario WHERE correo = %s', (e['admin'],))[0][0]
    assert ejecutar(url_admin_bd, """SELECT obligacion, periodo, presentada::text, numero_orden, pagado::text, registrado_por::text FROM est_declaracion
                                     WHERE tercero_id = %s ORDER BY obligacion""", (a['id'],)) == [
        ('igv_renta', '2026-10', '2026-11-16', '750123456', '1520.00', uid), ('plame', '2026-10', '2026-11-17', '750123457', '0.00', uid)]


def test_reglas_obligacion_ajena_presentada_antes_del_mes_siguiente_futura_y_repetida(cliente, url_admin_bd):
    e = empresa(url_admin_bd, es_estudio=True)
    t = token(cliente, e['admin'])
    b = estudio.cliente(cliente, t, estudio.RUC[1], 'Beta S.A.C.', regimen='nrus', obligaciones=['plame'])
    url = f"/api/estudio/clientes/{b['id']}/declaraciones"
    pedir = lambda **c: cliente.post(url, headers=cabecera(t), json={'obligacion': 'plame', 'periodo': '2026-10', 'presentada': '2026-11-10', 'numero_orden': '123456',
                                                                      'pagado': '0', **c})
    r = pedir(obligacion='igv_renta')
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'Beta S.A.C. no tiene la obligación PDT 621 IGV-Renta mensual'})
    r = pedir(presentada='2026-10-31')
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'la declaración de 2026-10 se presenta desde el mes siguiente'})
    r = pedir(periodo='2099-01', presentada='2099-02-15')
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'la fecha de presentación no puede ser futura'})
    assert pedir().status_code == 201
    r = pedir(numero_orden='999999')
    assert (r.status_code, r.json()) == (409, {'codigo': 'EXISTE', 'mensaje': 'PLAME (PDT 601) de 2026-10 ya está presentada (orden 123456 del 2026-11-10)'})
    for cambio in ({'numero_orden': '12345'}, {'numero_orden': "1' OR '1'='1"}, {'periodo': '2026-13'}, {'pagado': '-1'}, {'obligacion': 'renta'}, {'x': 1}):
        assert pedir(**cambio).status_code == 422, cambio
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM est_declaracion WHERE tercero_id = %s', (b['id'],)) == [(1,)]


def test_cliente_inexistente_o_ajeno_404_consulta_403_sin_token_401(cliente, url_admin_bd):
    e, f = empresa(url_admin_bd, es_estudio=True), empresa(url_admin_bd, es_estudio=True)
    t = token(cliente, e['admin'])
    a = estudio.cliente(cliente, t, estudio.RUC[0], 'Alfa S.A.C.')
    ajeno = estudio.cliente(cliente, token(cliente, f['admin']), estudio.RUC[0], 'Alfa S.A.C.')
    datos = {'obligacion': 'plame', 'periodo': '2026-10', 'presentada': '2026-11-10', 'numero_orden': '123456', 'pagado': '0'}
    for i in (ajeno['id'], str(uuid.uuid4())):
        r = cliente.post(f'/api/estudio/clientes/{i}/declaraciones', headers=cabecera(t), json=datos)
        assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'cliente del estudio inexistente'})
    url = f"/api/estudio/clientes/{a['id']}/declaraciones"
    assert cliente.post(url, headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))), json=datos).status_code == 403
    assert cliente.post(url, json=datos).status_code == 401
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM est_declaracion WHERE empresa_id IN (%s, %s)', (e['id'], f['id'])) == [(0,)]
