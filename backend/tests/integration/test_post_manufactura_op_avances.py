import uuid

from tests.integration.utils import manufactura
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol


def _avance(cliente, t, op_, **d):
    return cliente.post(f"/api/manufactura/ops/{op_['id']}/avances", json={'fecha': '2026-12-02', **d}, headers=cabecera(t))


def test_cada_etapa_recibe_lo_bueno_de_la_anterior_y_registra_merma_y_segunda(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = manufactura.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    x = manufactura.op(cliente, t, m)
    r = _avance(cliente, t, x, etapa='corte', entra='1000', sale='990', merma='10', observacion='Tizado con 1 % de merma')
    y = r.json()
    assert (r.status_code, y['estado'], y['ruta'][0]) == (201, 'en_proceso', {'orden': 1, 'etapa': 'CORTE', 'nombre': 'Corte', 'destino': 'planta', 'ruc_taller': None,
                                                                              'taller': None, 'entra': '1000.000', 'sale': '990.000', 'merma': '10.000', 'segunda': '0.000',
                                                                              'en_proceso': '0.000'})
    assert y['avances'] == [{'id': y['avances'][0]['id'], 'etapa': 'CORTE', 'fecha': '2026-12-02', 'entra': '1000.000', 'sale': '990.000', 'merma': '10.000', 'segunda': '0.000',
                             'guia': None, 'observacion': 'Tizado con 1 % de merma'}]
    # Costura en el taller: entran 990 con su guía y salen 970 buenas, 15 de segunda; quedan 5 en el taller
    r = _avance(cliente, t, x, etapa='COSTURA', entra='990', guia='t001-55')
    r = _avance(cliente, t, x, etapa='COSTURA', sale='970', segunda='15', guia='T002-9')
    c = r.json()['ruta'][1]
    assert (r.status_code, c['entra'], c['sale'], c['segunda'], c['en_proceso']) == (201, '990.000', '970.000', '15.000', '5.000')
    assert ejecutar(url_admin_bd, "SELECT etapa, guia FROM mfg_avance WHERE op_id = %s ORDER BY registrado", (x['id'],)) == [('CORTE', None), ('COSTURA', 'T001-55'),
                                                                                                                         ('COSTURA', 'T002-9')]


def test_no_entra_mas_de_lo_que_salio_ni_sale_mas_de_lo_que_entro(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = manufactura.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    x = manufactura.op(cliente, t, m)
    r = _avance(cliente, t, x, etapa='CORTE', entra='1000.001')
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'a Corte pueden entrar 1000.000 más (la cantidad de la OP) y el parte trae 1000.001'})
    assert _avance(cliente, t, x, etapa='CORTE', entra='600', sale='590').status_code == 201
    r = _avance(cliente, t, x, etapa='COSTURA', entra='591')
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'a Costura pueden entrar 590.000 más (lo que salió bueno de Corte) y el parte trae 591'})
    r = _avance(cliente, t, x, etapa='CORTE', merma='5', segunda='6')
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'en Corte hay 10.000 en proceso y el parte saca 11'})
    r = _avance(cliente, t, x, etapa='BORDADO', entra='1')
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'la etapa BORDADO no está en la ruta de la OP OPR-1'})
    r = cliente.post(f"/api/manufactura/ops/{x['id']}/avances", json={'fecha': '2026-11-30', 'etapa': 'CORTE', 'entra': '1'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'el avance no puede ser anterior a la OP'})
    for cuerpo in ({'etapa': 'CORTE'}, {'etapa': 'CORTE', 'entra': '-1'}, {'etapa': 'CORTE', 'entra': '1', 'guia': 'guia 1'}, {'etapa': 'CORTE', 'entra': '1', 'x': 1},
                   {'etapa': 'C', 'entra': '1'}, {'etapa': 'CORTE', 'entra': '1.0001'}):
        assert (_avance(cliente, t, x, **cuerpo).status_code, cuerpo) == (422, cuerpo)
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM mfg_avance WHERE op_id = %s', (x['id'],)) == [(1,)]


def test_op_anulada_409_otra_empresa_404_consulta_403_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = manufactura.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    x = manufactura.op(cliente, t, m)
    otra = empresa(url_admin_bd)
    manufactura.activar(url_admin_bd, otra)
    for i in (x['id'], str(uuid.uuid4())):
        r = cliente.post(f'/api/manufactura/ops/{i}/avances', json={'fecha': '2026-12-02', 'etapa': 'CORTE', 'entra': '1'}, headers=cabecera(token(cliente, otra['admin'])))
        assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'OP inexistente'})
    assert _avance(cliente, token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta')), x, etapa='CORTE', entra='1').status_code == 403
    assert cliente.post(f"/api/manufactura/ops/{x['id']}/avances", json={'fecha': '2026-12-02', 'etapa': 'CORTE', 'entra': '1'}).status_code == 401
    cliente.post(f"/api/manufactura/ops/{x['id']}/anulacion", json={'motivo': 'El cliente canceló el pedido'}, headers=cabecera(t))
    r = _avance(cliente, t, x, etapa='CORTE', entra='1')
    assert (r.status_code, r.json()) == (409, {'codigo': 'ESTADO', 'mensaje': 'la OP OPR-1 está anulada'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM mfg_avance WHERE op_id = %s', (x['id'],)) == [(0,)]
