from tests.integration.utils import textil
from tests.integration.utils.datos import cabecera, empresa, token, usuario_con_rol


def test_lista_los_lotes_con_su_saldo_y_filtra_los_que_tienen_saldo_y_por_hilo(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = textil.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    a = textil.ingreso(cliente, t, m)
    b = textil.ingreso(cliente, t, m, lote='L-2612', peso_bruto='300.000', tara='0', fecha='2026-11-11')
    textil.partida(cliente, t, [{'lote_id': a['id'], 'kilos': '1000'}])
    otro = textil.hilo(url_admin_bd, e, 'HIL-24-1', 'Hilo algodón 24/1')
    c = textil.ingreso(cliente, t, {**m, 'hilo': otro}, lote='L-9', fecha='2026-11-12')
    h = cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta')))
    r = cliente.get('/api/textil/hilos', headers=h)
    assert (r.status_code, [(x['registro'], x['asignado'], x['saldo']) for x in r.json()]) == (200, [('IHL-1', '1000.000', '0.000'), ('IHL-2', '0.000', '300.000'),
                                                                                                   ('IHL-3', '0.000', '1000.000')])
    assert [x['id'] for x in cliente.get('/api/textil/hilos', params={'con_saldo': 'true'}, headers=h).json()] == [b['id'], c['id']]
    assert [x['id'] for x in cliente.get('/api/textil/hilos', params={'item_id': otro}, headers=h).json()] == [c['id']]


def test_otra_empresa_no_los_ve_filtro_invalido_422_sin_token_401(cliente, url_admin_bd):
    otra = empresa(url_admin_bd)
    mo = textil.preparar(url_admin_bd, otra)
    textil.ingreso(cliente, token(cliente, otra['admin']), mo)
    e = empresa(url_admin_bd)
    textil.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    assert cliente.get('/api/textil/hilos', headers=cabecera(t)).json() == []
    r = cliente.get('/api/textil/hilos', params={'item_id': 'hilo'}, headers=cabecera(t))
    assert (r.status_code, r.json()['codigo']) == (422, 'DATOS')
    assert cliente.get('/api/textil/hilos').status_code == 401
