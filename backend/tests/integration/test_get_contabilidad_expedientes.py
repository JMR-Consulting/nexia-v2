from tests.integration.utils import expedientes as x
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol


def _fila(c: dict, sustentos: int, faltantes: list[str], lado: str = 'compra', ruc: str = '20131312955', tercero: str = 'Proveedor S.A.C.') -> dict:
    return {'id': c['id'], 'lado': lado, 'tipo': '01', 'comprobante': f"{c['serie']}-{c['numero']}", 'ruc': ruc, 'tercero': tercero, 'fecha': c['fecha_emision'],
            'periodo': c['fecha_emision'][:7], 'moneda': 'PEN', 'total': c['total'], 'estado': 'confirmado', 'sustentos': sustentos, 'faltantes': faltantes}


def test_los_comprobantes_de_compras_y_ventas_entran_solos_con_lo_que_les_falta(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    c = x.compra(cliente, url_admin_bd, e, t)
    v = x.venta(cliente, url_admin_bd, e, t)
    x.adjuntar(cliente, t, c['id'], 'orden_compra', numero='OC-4501')
    r = cliente.get('/api/contabilidad/expedientes', headers=cabecera(t))
    assert (r.status_code, r.json()) == (200, [_fila(c, 1, ['guia_remitente', 'constancia_pago']),
                                               _fila(v, 0, ['orden_compra', 'guia_remitente'], 'venta', '20100047218', 'Cliente S.A.C.')])
    # Persistencia: el índice es de Contabilidad, armado con el evento de cada comprobante
    assert ejecutar(url_admin_bd, 'SELECT lado, tipo, comprobante, periodo, total::text FROM ctb_comprobante WHERE empresa_id = %s ORDER BY lado', (e['id'],)) == [
        ('compra', '01', 'F001-123', '2026-11', '1180.00'), ('venta', '01', 'F001-88', '2026-11', '1180.00')]


def test_busca_por_numero_de_comprobante_ruc_razon_social_o_numero_de_sustento(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    c = x.compra(cliente, url_admin_bd, e, t)
    d = x.compra(cliente, url_admin_bd, e, t, numero='124', m=c['maestros'])
    v = x.venta(cliente, url_admin_bd, e, t)
    x.adjuntar(cliente, t, d['id'], 'guia_transportista', x.XML, 'guia.xml', numero='T001-55')
    for buscar, esperado in (('F001-124', [d['id']]), ('t001-55', [d['id']]), ('20100047218', [v['id']]), ('proveedor', [c['id'], d['id']]),
                             ('%%', []), ('_001', [])):
        r = cliente.get('/api/contabilidad/expedientes', params={'buscar': buscar}, headers=cabecera(t))
        assert (r.status_code, [f['id'] for f in r.json()]) == (200, esperado), buscar


def test_filtra_por_periodo_lado_e_incompletos(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    ejecutar(url_admin_bd, "DELETE FROM ctb_sustento_exigido WHERE empresa_id = %s AND NOT (lado = 'compra' AND tipo = '01' AND clase = 'orden_compra')", (e['id'],))
    t = token(cliente, e['admin'])
    c = x.compra(cliente, url_admin_bd, e, t)
    d = x.compra(cliente, url_admin_bd, e, t, numero='9', fecha='2026-10-05', m=c['maestros'])
    v = x.venta(cliente, url_admin_bd, e, t)
    x.adjuntar(cliente, t, c['id'], 'orden_compra')
    consulta = lambda **p: [f['id'] for f in cliente.get('/api/contabilidad/expedientes', params=p, headers=cabecera(t)).json()]
    assert consulta(periodo='2026-11') == [c['id'], v['id']]
    assert consulta(lado='compra') == [d['id'], c['id']]
    assert consulta(incompletos='true') == [d['id']]
    assert consulta(periodo='2026-12') == []


def test_rol_consulta_lee_y_no_ve_otra_empresa(cliente, url_admin_bd):
    otra = empresa(url_admin_bd)
    x.compra(cliente, url_admin_bd, otra, token(cliente, otra['admin']))
    e = empresa(url_admin_bd)
    r = cliente.get('/api/contabilidad/expedientes', headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))))
    assert (r.status_code, r.json()) == (200, [])


def test_filtros_invalidos_422_sin_contabilidad_403_y_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    for q in ({'periodo': '2026-13'}, {'lado': 'gasto'}, {'buscar': 'x'}, {'buscar': 'x' * 61}, {'limite': 0}, {'otro': 'x', 'limite': 1001}):
        r = cliente.get('/api/contabilidad/expedientes', params=q, headers=cabecera(t))
        assert (r.status_code, r.json()['codigo']) == (422, 'DATOS'), q
    ejecutar(url_admin_bd, "UPDATE modulo_empresa SET estado = 'suspendido' WHERE empresa_id = %s AND modulo = 'contabilidad'", (e['id'],))
    r = cliente.get('/api/contabilidad/expedientes', headers=cabecera(t))
    assert (r.status_code, r.json()) == (403, {'codigo': 'MODULO', 'mensaje': 'la empresa no tiene contratado el módulo Contabilidad'})
    assert cliente.get('/api/contabilidad/expedientes').status_code == 401
    assert cliente.get('/api/contabilidad/expedientes', headers=cabecera('x')).status_code == 401


def test_comprobante_solo_de_rubros_de_servicio_no_pide_guia_del_remitente(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    c = x.compra(cliente, url_admin_bd, e, t)
    assert cliente.get('/api/contabilidad/expedientes', headers=cabecera(t)).json()[0]['faltantes'] == ['orden_compra', 'guia_remitente', 'constancia_pago']
    assert cliente.put('/api/contabilidad/expedientes/rubros-sin-guia', json={'rubros': ['SRV']}, headers=cabecera(t)).status_code == 200
    r = cliente.get('/api/contabilidad/expedientes', headers=cabecera(t))
    assert (r.status_code, r.json()) == (200, [_fila(c, 0, ['orden_compra', 'constancia_pago'])])
    # El índice guarda los rubros de las líneas del comprobante, como llegaron en el evento de Compras
    assert ejecutar(url_admin_bd, """SELECT r.codigo FROM ctb_comprobante k JOIN rubro r ON r.id = ANY(k.rubros) WHERE k.documento_id = %s""", (c['id'],)) == [('SRV',)]
