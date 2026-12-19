from tests.integration.utils import estudio, tesoreria, ventas
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol


def _fila(c, obligacion, vence, estado, presentada=None, orden=None, responsable=None):
    return {'cliente_id': c['id'], 'ruc': c['ruc'], 'cliente': c['nombre'], 'responsable': responsable, 'obligacion': obligacion, 'periodo': '2026-10',
            'vence': vence, 'presentada': presentada, 'numero_orden': orden, 'estado': estado, 'prorroga': None}


def test_estado_de_cada_declaracion_del_periodo_contra_el_cronograma_y_honorarios(cliente, url_admin_bd):
    e = empresa(url_admin_bd, es_estudio=True)
    t = token(cliente, e['admin'])
    a = estudio.cliente(cliente, t, estudio.RUC[0], 'Alfa S.A.C.', honorario='800.00', responsable=e['admin'])
    b = estudio.cliente(cliente, t, estudio.RUC[1], 'Beta S.A.C.', regimen='mype', obligaciones=['igv_renta'], honorario='500.00')
    g = estudio.cliente(cliente, t, estudio.RUC[8], 'Gamma S.A.C.', buen_contribuyente=True, obligaciones=['igv_renta', 'plame'])
    d = estudio.cliente(cliente, t, estudio.RUC[3], 'Delta S.A.C.', honorario='300.00')
    cliente.put(f"/api/estudio/clientes/{d['id']}", headers=cabecera(t), json={'regimen': 'general', 'obligaciones': ['plame'], 'activo': False})
    estudio.declarar(cliente, t, a['id'], 'igv_renta', '2026-10', '2026-11-14', '750000001')
    estudio.declarar(cliente, t, g['id'], 'plame', '2026-10', '2026-11-25', '750000002')
    r = cliente.get('/api/estudio/panel', params={'periodo': '2026-10', 'al': '2026-11-17'}, headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))))
    # al 17/11: el 0 venció el 16 (PLAME vencida); el 1 vence hoy (por vencer); buenos contribuyentes vencen el 24 (5 días hábiles: pendiente);
    # el PLAME de Gamma se presentó el 25, después del 24 (fuera de plazo); Delta está inactivo
    assert (r.status_code, r.json()) == (200, {'periodo': '2026-10', 'al': '2026-11-17', 'clientes': 3, 'honorarios': '1300.00',
                                               'resumen': {'vencida': 1, 'por_vencer': 1, 'pendiente': 1, 'presentada_tarde': 1, 'presentada': 1, 'sin_cronograma': 0},
                                               'declaraciones': [
        _fila(a, 'igv_renta', '2026-11-16', 'presentada', '2026-11-14', '750000001', e['admin']), _fila(a, 'plame', '2026-11-16', 'vencida', responsable=e['admin']),
        _fila(b, 'igv_renta', '2026-11-17', 'por_vencer'),
        _fila(g, 'igv_renta', '2026-11-24', 'pendiente'), _fila(g, 'plame', '2026-11-24', 'presentada_tarde', '2026-11-25', '750000002')], 'cobranzas': []})
    # el 11/11 faltan 3 días hábiles para el 16 (12, 13 y 16): por vencer; para el 17, 4: pendiente; el 10/11, para el 16, 4: pendiente
    estados = lambda al: [x['estado'] for x in cliente.get('/api/estudio/panel', params={'periodo': '2026-10', 'al': al}, headers=cabecera(t)).json()['declaraciones']]
    assert estados('2026-11-11') == ['presentada', 'por_vencer', 'pendiente', 'pendiente', 'presentada_tarde']
    assert estados('2026-11-10')[1] == 'pendiente'
    # un periodo sin cronograma publicado
    assert {x['estado'] for x in cliente.get('/api/estudio/panel', params={'periodo': '2028-03'}, headers=cabecera(t)).json()['declaraciones']} == {'sin_cronograma'}


def test_cobranza_de_honorarios_por_cliente_neta_de_notas_de_credito_con_vencido_y_detraccion(cliente, url_admin_bd):
    e = empresa(url_admin_bd, es_estudio=True)
    t = token(cliente, e['admin'])
    m = ventas.maestros(url_admin_bd, e, estudio.RUC[0])
    a = estudio.cliente(cliente, t, estudio.RUC[0], 'no se usa: el tercero ya existe')
    otro = ejecutar(url_admin_bd, "INSERT INTO tercero (empresa_id, tipo_documento, numero_documento, nombre, es_cliente) VALUES (%s,'6',%s,'No es cliente S.A.C.',true) RETURNING id::text",
                    (e['id'], estudio.RUC[1]))[0][0]
    bcp = tesoreria.cuenta(url_admin_bd, e)
    tesoreria.cuenta(url_admin_bd, e, 'BN', 'detracciones', contable='107101')
    vender = lambda **c: cliente.post('/api/ventas', headers=cabecera(t), json={'tipo': '01', 'cliente_id': m['cliente'], 'serie': 'F001',
                                                                                'lineas': [{'item_id': m['servicio'], 'cantidad': '1', 'base': '1000.00'}], **c}).json()
    f1 = vender(numero='1', fecha_emision='2026-10-05', fecha_vencimiento='2026-10-20', detraccion_codigo='025')
    vender(numero='2', fecha_emision='2026-11-05', fecha_vencimiento='2026-12-05', detraccion_codigo='025')
    vender(numero='3', fecha_emision='2026-11-05', cliente_id=otro)
    vender(tipo='07', serie='FC01', numero='1', fecha_emision='2026-10-10', referencia_id=f1['id'], motivo='09', lineas=[{'item_id': m['servicio'], 'cantidad': '1', 'base': '100.00'}])
    r = cliente.post('/api/tesoreria/cobros', headers=cabecera(t), json={'cuenta_id': bcp, 'documento_id': f1['id'], 'fecha': '2026-11-02', 'importe': '500.00', 'detraccion': '118.00'})
    assert r.status_code == 201
    r = cliente.get('/api/estudio/panel', params={'periodo': '2026-10', 'al': '2026-11-17'}, headers=cabecera(t))
    # facturado 1,180 × 2; nota de crédito 118 a la F001-1; cobrado 500 + detracción 118. Vencida solo la F001-1: 1,180 - 118 - 618 = 444.
    # Detracción pendiente: la de la F001-2 (10 % de 1,180). La F001-3 es de un tercero que no es cliente del estudio.
    assert (r.status_code, r.json()['cobranzas']) == (200, [{'cliente_id': a['id'], 'cliente': a['nombre'], 'ruc': estudio.RUC[0], 'moneda': 'PEN', 'comprobantes': 2,
                                                            'facturado': '2360.00', 'notas_credito': '118.00', 'cobrado': '618.00', 'por_cobrar': '1624.00',
                                                            'vencido': '444.00', 'detraccion_pendiente': '118.00'}])
    assert ejecutar(url_admin_bd, 'SELECT comprobante, importe::text, cobrado::text, detraccion::text, detraccion_cobrada::text FROM est_honorario WHERE empresa_id = %s ORDER BY comprobante',
                    (e['id'],)) == [('F001-1', '1180.00', '618.00', '118.00', '118.00'), ('F001-2', '1180.00', '0.00', '118.00', '0.00'), ('FC01-1', '-118.00', '0.00', '0.00', '0.00')]


def test_periodo_invalido_422_sin_modulo_403_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd, es_estudio=True)
    t = token(cliente, e['admin'])
    for p in ({'periodo': '2026-13'}, {}, {'periodo': '2026-10', 'al': 'ayer'}):
        assert cliente.get('/api/estudio/panel', params=p, headers=cabecera(t)).status_code == 422, p
    c = empresa(url_admin_bd, edicion='confeccion')
    assert cliente.get('/api/estudio/panel', params={'periodo': '2026-10'}, headers=cabecera(token(cliente, c['admin']))).status_code == 403
    assert cliente.get('/api/estudio/panel', params={'periodo': '2026-10'}).status_code == 401
