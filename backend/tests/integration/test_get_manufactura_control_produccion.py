from tests.integration.utils import manufactura
from tests.integration.utils.datos import cabecera, empresa, token, usuario_con_rol


def test_por_op_a_producir_en_proceso_terminadas_y_por_ingresar(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = manufactura.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    a = manufactura.op(cliente, t, m)
    b = manufactura.op(cliente, t, m, entrega='2026-12-15', cantidad='500', pedido=None)
    cliente.post(f"/api/manufactura/ops/{b['id']}/avances", json={'fecha': '2026-12-02', 'etapa': 'CORTE', 'entra': '500', 'sale': '480', 'merma': '5'}, headers=cabecera(t))
    manufactura.terminada(cliente, t, a)
    c = token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))
    r = cliente.get('/api/manufactura/control-produccion', headers=cabecera(c))
    fila = lambda x, registro, pedido, entrega, estado, a_producir, en_proceso, terminadas, segundas, merma, ingresadas, por_ingresar, faltan: {
        'id': x['id'], 'registro': registro, 'producto': 'POLO-PIMA', 'descripcion': 'Polo pima manga corta', 'pedido': pedido, 'entrega': entrega, 'estado': estado,
        'a_producir': a_producir, 'en_proceso': en_proceso, 'terminadas': terminadas, 'segundas': segundas, 'merma': merma, 'ingresadas': ingresadas,
        'por_ingresar': por_ingresar, 'faltan': faltan}
    assert (r.status_code, r.json()) == (200, [
        fila(b, 'OPR-2', None, '2026-12-15', 'en_proceso', '500.000', '15.000', '0.000', '0.000', '5.000', '0.000', '0.000', '500.000'),
        fila(a, 'OPR-1', 'PO-4501', '2026-12-20', 'en_proceso', '1000.000', '0.000', '960.000', '25.000', '15.000', '0.000', '960.000', '40.000')])
    assert cliente.post(f"/api/manufactura/ops/{a['id']}/liquidacion", json={'fecha': '2026-12-06'}, headers=cabecera(t)).status_code == 201
    assert [x['registro'] for x in cliente.get('/api/manufactura/control-produccion', headers=cabecera(t)).json()] == ['OPR-2']
    r = cliente.get('/api/manufactura/control-produccion', params={'liquidadas': True}, headers=cabecera(t))
    assert r.json()[1] == fila(a, 'OPR-1', 'PO-4501', '2026-12-20', 'liquidada', '1000.000', '0.000', '960.000', '25.000', '15.000', '960.000', '0.000', '40.000')


def test_otra_empresa_no_ve_filtro_invalido_422_sin_modulo_403_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = manufactura.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    manufactura.op(cliente, t, m)
    otra = empresa(url_admin_bd)
    manufactura.activar(url_admin_bd, otra)
    assert cliente.get('/api/manufactura/control-produccion', headers=cabecera(token(cliente, otra['admin']))).json() == []
    assert cliente.get('/api/manufactura/control-produccion', params={'liquidadas': 'quizas'}, headers=cabecera(t)).status_code == 422
    sin = empresa(url_admin_bd)
    r = cliente.get('/api/manufactura/control-produccion', headers=cabecera(token(cliente, sin['admin'])))
    assert (r.status_code, r.json()) == (403, {'codigo': 'MODULO', 'mensaje': 'la empresa no tiene contratado el módulo Manufactura'})
    assert cliente.get('/api/manufactura/control-produccion').status_code == 401


def test_lo_ingresado_por_partes_cuenta_como_ingresado(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = manufactura.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    x = manufactura.con_tela_cortada(cliente, url_admin_bd, e, t, m)
    manufactura.terminada(cliente, t, x)
    cliente.post(f"/api/manufactura/ops/{x['id']}/ingresos", json={'fecha': '2026-12-05', 'almacen': 'PRINCIPAL', 'cantidad': '400'}, headers=cabecera(t))
    r = cliente.get('/api/manufactura/control-produccion', headers=cabecera(t))
    assert (r.status_code, [(y['registro'], y['terminadas'], y['ingresadas'], y['por_ingresar']) for y in r.json()]) == (200, [('OPR-1', '960.000', '400.000', '560.000')])
