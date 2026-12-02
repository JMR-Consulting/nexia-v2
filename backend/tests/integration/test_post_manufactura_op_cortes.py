import uuid

from tests.integration.utils import manufactura
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol


def test_crea_la_orden_de_corte_de_la_op_con_tizado_correlativo_y_tela_por_componente(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = manufactura.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    x = manufactura.op(cliente, t, m)
    r = cliente.post(f"/api/manufactura/ops/{x['id']}/cortes", json={'fecha': '2026-12-02', 'prendas': 1000, 'observacion': 'Tizado de tallas S a XL',
                     'telas': [{'componente': 'cuerpo', 'item_id': m['tela'], 'partida': 'ptx-1', 'programado': '200'},
                               {'componente': 'MANGA', 'item_id': m['tela'], 'programado': '48.5'}]}, headers=cabecera(t))
    c = r.json()
    assert (r.status_code, c) == (201, {'id': c['id'], 'registro': 'OCO-1', 'op_id': x['id'], 'op': 'OPR-1', 'tizado': '001', 'fecha': '2026-12-02', 'prendas': 1000,
                                        'estado': 'abierta', 'cierre': None, 'observacion': 'Tizado de tallas S a XL',
                                        'telas': [manufactura.sin_movimiento(1, 'CUERPO', m['tela'], 'TEL-JER', 'Jersey 30/1 pima', 'PTX-1', '200.000'),
                                                  manufactura.sin_movimiento(2, 'MANGA', m['tela'], 'TEL-JER', 'Jersey 30/1 pima', None, '48.500')],
                                        'atenciones': [], 'tendidos': [], 'mermas': []})
    assert uuid.UUID(c['id'])
    # el segundo tizado de la misma OP es el 002
    r = cliente.post(f"/api/manufactura/ops/{x['id']}/cortes", json={'fecha': '2026-12-03', 'telas': [{'componente': 'CUERPO', 'item_id': m['tela'], 'programado': '10'}]},
                     headers=cabecera(t))
    assert (r.status_code, r.json()['registro'], r.json()['tizado'], r.json()['prendas']) == (201, 'OCO-2', '002', None)
    assert ejecutar(url_admin_bd, "SELECT tizado, prendas, estado FROM mfg_corte WHERE op_id = %s ORDER BY tizado", (x['id'],)) == [('001', 1000, 'abierta'),
                                                                                                                                   ('002', None, 'abierta')]
    assert ejecutar(url_admin_bd, """SELECT l.linea, l.componente, l.partida, l.programado::text FROM mfg_corte_tela l WHERE l.corte_id = %s ORDER BY l.linea""",
                    (c['id'],)) == [(1, 'CUERPO', 'PTX-1', '200.000'), (2, 'MANGA', None, '48.500')]


def test_solo_telas_ni_antes_de_la_op_ni_en_op_anulada(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = manufactura.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    x = manufactura.op(cliente, t, m)
    ir = lambda **d: cliente.post(f"/api/manufactura/ops/{x['id']}/cortes", json={'fecha': '2026-12-02', 'telas': [{'componente': 'CUERPO', 'item_id': m['tela'],
                                                                                                                      'programado': '10'}], **d}, headers=cabecera(t))
    r = ir(telas=[{'componente': 'CUERPO', 'item_id': m['etiqueta'], 'programado': '10'}])
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'no es una tela: ETQ'})
    falso = str(uuid.uuid4())
    r = ir(telas=[{'componente': 'CUERPO', 'item_id': falso, 'programado': '10'}])
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': f'ítem inexistente: {falso}'})
    r = ir(fecha='2026-11-30')
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'la orden de corte no puede ser anterior a la OP'})
    for cuerpo in ({'telas': []}, {'telas': [{'componente': 'CUERPO', 'item_id': m['tela'], 'programado': '1'}, {'componente': 'cuerpo', 'item_id': m['tela'], 'programado': '1'}]},
                   {'telas': [{'componente': 'C', 'item_id': m['tela'], 'programado': '1'}]}, {'telas': [{'componente': 'CUERPO', 'item_id': 'x', 'programado': '1'}]},
                   {'telas': [{'componente': 'CUERPO', 'item_id': m['tela'], 'programado': '0'}]},
                   {'telas': [{'componente': 'CUERPO', 'item_id': m['tela'], 'programado': '1.0001'}]},
                   {'telas': [{'componente': 'CUERPO', 'item_id': m['tela'], 'programado': '1', 'partida': "1'; DROP TABLE mfg_corte;--"}]},
                   {'observacion': '<script>alert(1)</script>' * 10}, {'prendas': 0}, {'tizado': '001'}):
        assert (ir(**cuerpo).status_code, cuerpo) == (422, cuerpo)
    cliente.post(f"/api/manufactura/ops/{x['id']}/anulacion", json={'motivo': 'El cliente canceló el pedido'}, headers=cabecera(t))
    r = ir()
    assert (r.status_code, r.json()) == (409, {'codigo': 'ESTADO', 'mensaje': 'la OP OPR-1 está anulada'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM mfg_corte WHERE op_id = %s', (x['id'],)) == [(0,)]


def test_otra_empresa_404_consulta_403_sin_modulo_403_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = manufactura.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    x = manufactura.op(cliente, t, m)
    cuerpo = {'fecha': '2026-12-02', 'telas': [{'componente': 'CUERPO', 'item_id': m['tela'], 'programado': '10'}]}
    otra = empresa(url_admin_bd)
    manufactura.activar(url_admin_bd, otra)
    for i in (x['id'], str(uuid.uuid4())):
        r = cliente.post(f'/api/manufactura/ops/{i}/cortes', json=cuerpo, headers=cabecera(token(cliente, otra['admin'])))
        assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'OP inexistente'})
    r = cliente.post(f"/api/manufactura/ops/{x['id']}/cortes", json=cuerpo, headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))))
    assert r.status_code == 403
    sin = empresa(url_admin_bd)
    r = cliente.post(f"/api/manufactura/ops/{x['id']}/cortes", json=cuerpo, headers=cabecera(token(cliente, sin['admin'])))
    assert (r.status_code, r.json()) == (403, {'codigo': 'MODULO', 'mensaje': 'la empresa no tiene contratado el módulo Manufactura'})
    assert cliente.post(f"/api/manufactura/ops/{x['id']}/cortes", json=cuerpo).status_code == 401
    assert cliente.post('/api/manufactura/ops/no-es-uuid/cortes', json=cuerpo, headers=cabecera(t)).status_code == 422
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM mfg_corte WHERE op_id = %s', (x['id'],)) == [(0,)]


def test_sin_el_submodulo_corte_403_y_la_op_sigue_operando(cliente, url_admin_bd):
    # D-168: Corte se contrata y se desmonta por separado; sin él, Manufactura sigue con sus OP
    e = empresa(url_admin_bd)
    m = manufactura.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    x = manufactura.op(cliente, t, m)
    manufactura.sin_submodulo(url_admin_bd, e, 'corte')
    r = cliente.post(f"/api/manufactura/ops/{x['id']}/cortes", json={'fecha': '2026-12-02', 'telas': [{'componente': 'CUERPO', 'item_id': m['tela'], 'programado': '10'}]},
                     headers=cabecera(t))
    assert (r.status_code, r.json()) == (403, {'codigo': 'MODULO', 'mensaje': 'la empresa no tiene contratado el módulo Manufactura · Corte'})
    assert cliente.get('/api/manufactura/cortes', headers=cabecera(t)).status_code == 403
    manufactura.terminada(cliente, t, x)
    assert cliente.post(f"/api/manufactura/ops/{x['id']}/liquidacion", json={'fecha': '2026-12-06'}, headers=cabecera(t)).status_code == 201
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM mfg_corte WHERE op_id = %s', (x['id'],)) == [(0,)]
