from tests.integration.utils import manufactura
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol


def _cerrar(cliente, t, fecha):
    return cliente.post('/api/manufactura/proceso', json={'fecha': fecha}, headers=cabecera(t))


def _asiento(url, e, documento):
    return ejecutar(url, """SELECT c.codigo, l.cargo::text, l.abono::text, o.codigo FROM asiento a JOIN asiento_linea l ON l.empresa_id = a.empresa_id AND l.asiento_id = a.id
                            JOIN cuenta c ON c.id = l.cuenta_id LEFT JOIN objeto_costo o ON o.id = l.anexo_id JOIN evento v ON v.id = a.evento_id
                            WHERE v.tipo = 'manufactura.proceso' AND a.documento_id = %s ORDER BY l.orden, c.codigo""", (documento,))


def test_lleva_a_la_23_el_costo_de_las_op_en_proceso_y_lo_saca_al_liquidar(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = manufactura.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    x = manufactura.con_tela_cortada(cliente, url_admin_bd, e, t, m)
    # Al primer cierre la OP tiene S/ 3,780.00 de tela y sigue en corte
    r = _cerrar(cliente, t, '2026-12-15')
    y = r.json()
    assert (r.status_code, y['fecha'], y['ajustes'], y['en_23']) == (201, '2026-12-15', [
        {'op': 'OPR-1', 'cuenta': '231201', 'antes': '0.00', 'ahora': '3780.00', 'importe': '3780.00'}],
        [{'op_id': x['id'], 'op': 'OPR-1', 'cuenta': '231201', 'importe': '3780.00'}])
    assert (y['cierres'][0]['registro'], y['cierres'][0]['ajuste']) == ('PEP-1', '3780.00')
    pep = ejecutar(url_admin_bd, "SELECT id FROM documento WHERE empresa_id = %s AND serie = 'PEP' AND numero = '1'", (e['id'],))[0][0]
    assert _asiento(url_admin_bd, e, pep) == [('231201', '3780.00', '0.00', 'OPR-1'), ('713101', '0.00', '3780.00', None)]
    r = _cerrar(cliente, t, '2026-12-15')
    assert (r.status_code, r.json()) == (409, {'codigo': 'SIN_CAMBIOS', 'mensaje': 'la 23 ya está igual al costo de las OP en proceso'})
    # Cuando alguna prenda sale de Corte, la OP pasa a la 231202 en el siguiente cierre
    cliente.post(f"/api/manufactura/ops/{x['id']}/avances", json={'fecha': '2026-12-16', 'etapa': 'CORTE', 'entra': '1000', 'sale': '400'}, headers=cabecera(t))
    r = _cerrar(cliente, t, '2026-12-31')
    assert r.status_code == 201, r.text
    assert r.json()['ajustes'] == [{'op': 'OPR-1', 'cuenta': '231201', 'antes': '3780.00', 'ahora': '0.00', 'importe': '-3780.00'},
                                   {'op': 'OPR-1', 'cuenta': '231202', 'antes': '0.00', 'ahora': '3780.00', 'importe': '3780.00'}]
    pep2 = ejecutar(url_admin_bd, "SELECT id FROM documento WHERE empresa_id = %s AND serie = 'PEP' AND numero = '2'", (e['id'],))[0][0]
    assert _asiento(url_admin_bd, e, pep2) == [('231202', '3780.00', '0.00', 'OPR-1'), ('713101', '0.00', '3780.00', None), ('231201', '0.00', '3780.00', 'OPR-1'),
                                               ('713101', '3780.00', '0.00', None)]
    # Al liquidar, lo que la OP tenía en la 23 sale contra la 713101 y la prenda entra a la 21
    for etapa, entra, sale, merma in (('CORTE', '0', '590', '10'), ('COSTURA', '990', '990', '0'), ('ACABADO', '990', '990', '0')):
        cliente.post(f"/api/manufactura/ops/{x['id']}/avances", json={'fecha': '2026-12-20', 'etapa': etapa, 'entra': entra, 'sale': sale, 'merma': merma}, headers=cabecera(t))
    assert cliente.post(f"/api/manufactura/ops/{x['id']}/liquidacion", json={'fecha': '2026-12-31', 'almacen': 'PRINCIPAL'}, headers=cabecera(t)).status_code == 201
    lop = ejecutar(url_admin_bd, "SELECT id FROM documento WHERE empresa_id = %s AND serie = 'LOP'", (e['id'],))[0][0]
    assert _asiento(url_admin_bd, e, lop) == [('231202', '0.00', '3780.00', 'OPR-1'), ('713101', '3780.00', '0.00', None)]
    assert cliente.get('/api/manufactura/proceso', headers=cabecera(t)).json()['en_23'] == []
    assert ejecutar(url_admin_bd, 'SELECT sum(importe)::text FROM mfg_proceso WHERE op_id = %s', (x['id'],)) == [('0.00',)]


def test_lo_que_entro_a_la_21_por_partes_no_queda_en_la_23(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = manufactura.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    x = manufactura.con_tela_cortada(cliente, url_admin_bd, e, t, m)
    manufactura.terminada(cliente, t, x)
    # 400 de 1,000 entraron a la 21 por 1,512.00: en la 23 quedan 3,780.00 − 1,512.00 = 2,268.00 (D-172)
    assert cliente.post(f"/api/manufactura/ops/{x['id']}/ingresos", json={'fecha': '2026-12-05', 'almacen': 'PRINCIPAL', 'cantidad': '400'}, headers=cabecera(t)).status_code == 201
    r = _cerrar(cliente, t, '2026-12-31')
    assert (r.status_code, r.json()['ajustes']) == (201, [{'op': 'OPR-1', 'cuenta': '231202', 'antes': '0.00', 'ahora': '2268.00', 'importe': '2268.00'}])
    assert ejecutar(url_admin_bd, 'SELECT sum(importe)::text FROM mfg_proceso WHERE op_id = %s', (x['id'],)) == [('2268.00',)]


def test_sin_contabilidad_409_datos_invalidos_422_consulta_403_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    manufactura.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    for cuerpo in ({}, {'fecha': '2026-02-30'}, {'fecha': '2026-12-31', 'importe': '1'}):
        assert (cliente.post('/api/manufactura/proceso', json=cuerpo, headers=cabecera(t)).status_code, cuerpo) == (422, cuerpo)
    r = _cerrar(cliente, t, '2026-12-15')
    assert (r.status_code, r.json()) == (409, {'codigo': 'SIN_CAMBIOS', 'mensaje': 'la 23 ya está igual al costo de las OP en proceso'})
    ejecutar(url_admin_bd, "DELETE FROM modulo_empresa WHERE empresa_id = %s AND modulo = 'contabilidad' RETURNING modulo", (e['id'],))
    r = _cerrar(cliente, t, '2026-12-31')
    assert (r.status_code, r.json()) == (409, {'codigo': 'MODULO', 'mensaje': 'la 23 se ajusta con un asiento: la empresa no tiene contratado el módulo Contabilidad'})
    assert _cerrar(cliente, token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta')), '2026-12-31').status_code == 403
    assert cliente.post('/api/manufactura/proceso', json={'fecha': '2026-12-31'}).status_code == 401
