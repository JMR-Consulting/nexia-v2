import uuid

from tests.integration.utils import agro, almacenes
from tests.integration.utils.compras import lineas_asiento
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol

URL = '/api/agro/liquidaciones'
FACTURA = {'fecha': '2026-12-03', 'productor_documento': '20512345671', 'comprobante': '01', 'serie': 'e001', 'numero': '0000125', 'afectacion': 'gravado',
           'detraccion_codigo': '032'}


def _del_acopiador(cliente, t, m, **cambios):
    return agro.aceptada(cliente, t, m, productor_documento='20512345671', **cambios)


def test_factura_del_acopiador_gravada_con_detraccion_cartera_y_asiento(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    m = agro.preparar_liquidacion(url_admin_bd, cliente, e, t)
    rec = _del_acopiador(cliente, t, m)
    r = cliente.post(URL, json={**FACTURA, 'recepciones': [rec['id']]}, headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'contador'))))
    x = r.json()
    assert (r.status_code, x) == (201, {'id': x['id'], 'registro': 'LQA-1', 'fecha': '2026-12-03', 'productor_documento': '20512345671', 'productor': 'Agrícola Valle Sur S.A.C.',
                                        'comprobante': '01', 'numero': 'E001-125', 'afectacion': 'gravado', 'base': '22200.00', 'igv': '3996.00', 'total': '26196.00',
                                        'igv_retenido': '0.00', 'a_pagar': '26196.00', 'detraccion_codigo': '032', 'detraccion': '2619.60', 'almacen': None,
                                        'estado': 'registrada', 'asiento_id': x['asiento_id'],
                                        'lineas': [{'recepcion': 'TBR-1', 'producto': 'PAP-SEC', 'calibre': 'G', 'categoria': 'EXTRA', 'kilos': '1200.000', 'precio': '12.5000',
                                                    'descuento': None, 'importe': '15000.00'},
                                                   {'recepcion': 'TBR-1', 'producto': 'PAP-SEC', 'calibre': 'M', 'categoria': 'PRIMERA', 'kilos': '600.000', 'precio': '10.0000',
                                                    'descuento': None, 'importe': '6000.00'},
                                                   {'recepcion': 'TBR-1', 'producto': 'PAP-SEC', 'calibre': 'C', 'categoria': 'SEGUNDA', 'kilos': '200.000', 'precio': '6.0000',
                                                    'descuento': None, 'importe': '1200.00'}]})
    assert lineas_asiento(url_admin_bd, x['asiento_id']) == [('602101', '22200.00', '0.00', None), ('401111', '3996.00', '0.00', None), ('421201', '0.00', '26196.00', None)]
    assert ejecutar(url_admin_bd, 'SELECT comprobante, total::text, detraccion::text FROM tes_documento WHERE documento_id = %s', (x['id'],)) == [('E001-125', '26196.00', '2619.60')]
    # D-247: la factura del productor entra al índice de comprobantes de compra (sustento del 13.1)
    assert ejecutar(url_admin_bd, 'SELECT lado, tipo, comprobante, total::text FROM ctb_comprobante WHERE documento_id = %s', (x['id'],)) == [('compra', '01', 'E001-125', '26196.00')]
    assert cliente.get(f"/api/agro/recepciones/{rec['id']}", headers=cabecera(t)).json()['liquidacion'] == 'LQA-1'


def test_liquidacion_de_compra_retiene_el_igv_y_se_paga_el_neto(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    m = agro.preparar_liquidacion(url_admin_bd, cliente, e, t)
    rec = agro.aceptada(cliente, t, m)
    r = cliente.post(URL, json={**FACTURA, 'productor_documento': '41234567', 'comprobante': '04', 'serie': 'E001', 'numero': '31', 'recepciones': [rec['id']]},
                     headers=cabecera(t))
    x = r.json()
    assert (r.status_code, x['comprobante'], x['igv'], x['igv_retenido'], x['a_pagar'], x['detraccion']) == (201, '04', '3996.00', '3996.00', '22200.00', '2619.60')
    assert lineas_asiento(url_admin_bd, x['asiento_id']) == [('602101', '22200.00', '0.00', None), ('401111', '3996.00', '0.00', None), ('401113', '0.00', '3996.00', None),
                                                             ('421201', '0.00', '22200.00', None)]
    assert ejecutar(url_admin_bd, 'SELECT total::text, detraccion::text FROM tes_documento WHERE documento_id = %s', (x['id'],)) == [('22200.00', '2619.60')]
    assert ejecutar(url_admin_bd, 'SELECT lado, tipo, comprobante, total::text FROM ctb_comprobante WHERE documento_id = %s', (x['id'],)) == [('compra', '04', 'E001-31', '26196.00')]


def test_descuento_por_calidad_rebaja_el_precio_exonerado_con_detraccion_035(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    m = agro.preparar_liquidacion(url_admin_bd, cliente, e, t)
    rec = _del_acopiador(cliente, t, m, calidad={**agro.CALIDAD, 'dictamen': 'aceptado_descuento', 'descuento': '2.50'})
    r = cliente.post(URL, json={**FACTURA, 'afectacion': 'exonerado', 'detraccion_codigo': '035', 'recepciones': [rec['id']]}, headers=cabecera(t))
    x = r.json()
    assert (r.status_code, [(y['precio'], y['descuento'], y['importe']) for y in x['lineas']], x['base'], x['igv'], x['total'], x['detraccion']) == (
        201, [('12.5000', '2.50', '14625.00'), ('10.0000', '2.50', '5850.00'), ('6.0000', '2.50', '1170.00')], '21645.00', '0.00', '21645.00', '324.68')
    assert lineas_asiento(url_admin_bd, x['asiento_id']) == [('602101', '21645.00', '0.00', None), ('421201', '0.00', '21645.00', None)]


def test_con_almacenes_ingresa_al_kardex_al_costo_de_la_compra(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    m = agro.preparar(url_admin_bd, e)
    agro.ficha(cliente, t, m)
    cliente.put(f"/api/agro/productos/{m['paprika']}/precios", json=agro.PRECIOS, headers=cabecera(t))
    agro.cuentas_rubro(url_admin_bd, e, afecta_almacen=True)
    almacenes.activar(url_admin_bd, e)
    almacenes.almacen(url_admin_bd, e)
    rec = _del_acopiador(cliente, t, m)
    r = cliente.post(URL, json={**FACTURA, 'recepciones': [rec['id']]}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'indique el almacén: el producto ingresa al kárdex'})
    r = cliente.post(URL, json={**FACTURA, 'almacen': 'PRINCIPAL', 'recepciones': [rec['id']]}, headers=cabecera(t))
    x = r.json()
    assert (r.status_code, x['almacen']) == (201, 'PRINCIPAL')
    assert lineas_asiento(url_admin_bd, x['asiento_id']) == [('602101', '22200.00', '0.00', None), ('401111', '3996.00', '0.00', None), ('421201', '0.00', '26196.00', None),
                                                             ('241101', '22200.00', '0.00', None), ('612101', '0.00', '22200.00', None)]
    assert ejecutar(url_admin_bd, """SELECT mi.tipo, mi.cantidad::text, mi.costo_total::text FROM movimiento_inventario mi JOIN lote l ON l.id = mi.lote_id
                                     WHERE l.item_id = %s""", (m['paprika'],)) == [('ingreso', '2000.000000', '22200.00')]


def test_recepcion_rechazada_por_evaluar_ajena_y_ya_liquidada(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    m = agro.preparar_liquidacion(url_admin_bd, cliente, e, t)
    rec = _del_acopiador(cliente, t, m)
    por_evaluar = agro.recepcion(cliente, t, m, productor_documento='20512345671', guia='EG01-126')
    rechazada = agro.aceptada(cliente, t, m, calidad={'fecha': '2026-12-02', 'muestra': '5', 'dictamen': 'rechazado', 'observacion': 'Hongo'},
                              productor_documento='20512345671', guia='EG01-127')
    ajena = agro.aceptada(cliente, t, m, guia='EG01-128')
    casos = ((por_evaluar['id'], 409, 'la recepción TBR-2 está por evaluar: se liquida lo aceptado'),
             (rechazada['id'], 409, 'la recepción TBR-3 está rechazada: se liquida lo aceptado'),
             (ajena['id'], 422, 'la recepción TBR-4 no es del productor Agrícola Valle Sur S.A.C.'))
    for i, estado, mensaje in casos:
        r = cliente.post(URL, json={**FACTURA, 'recepciones': [i]}, headers=cabecera(t))
        assert (r.status_code, r.json()['mensaje']) == (estado, mensaje)
    assert cliente.post(URL, json={**FACTURA, 'recepciones': [rec['id']]}, headers=cabecera(t)).status_code == 201
    r = cliente.post(URL, json={**FACTURA, 'numero': '126', 'recepciones': [rec['id']]}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'ESTADO', 'mensaje': 'la recepción TBR-1 ya se liquidó en LQA-1'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM agr_liquidacion WHERE empresa_id = %s', (e['id'],)) == [(1,)]


def test_comprobante_repetido_409_sin_precio_422_detraccion_bajo_el_minimo_422_y_fecha_anterior_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    m = agro.preparar_liquidacion(url_admin_bd, cliente, e, t)
    a = _del_acopiador(cliente, t, m)
    b = _del_acopiador(cliente, t, m, guia='EG01-126', peso_bruto='40.000', tara='0.000')
    cliente.post(URL, json={**FACTURA, 'recepciones': [a['id']]}, headers=cabecera(t))
    r = cliente.post(URL, json={**FACTURA, 'numero': '00125', 'recepciones': [b['id']]}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'DUPLICADO', 'mensaje': 'el comprobante E001-125 del productor ya se liquidó'})
    r = cliente.post(URL, json={**FACTURA, 'numero': '9', 'afectacion': 'exonerado', 'detraccion_codigo': '035', 'recepciones': [b['id']]}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'la operación no supera S/ 700.00: no corresponde detracción'})
    r = cliente.post(URL, json={**FACTURA, 'numero': '9', 'fecha': '2026-12-01', 'recepciones': [b['id']]}, headers=cabecera(t))
    assert (r.status_code, r.json()['mensaje']) == (422, 'la liquidación no puede ser anterior a la recepción TBR-2 (2026-12-02)')
    ejecutar(url_admin_bd, "DELETE FROM agr_precio WHERE empresa_id = %s AND calibre = 'C' RETURNING 1", (e['id'],))
    r = cliente.post(URL, json={**FACTURA, 'numero': '9', 'recepciones': [b['id']]}, headers=cabecera(t))
    assert (r.status_code, r.json()['mensaje']) == (422, 'falta el precio a la fecha de la recepción de: PAP-SEC C/SEGUNDA')
    r = cliente.post(URL, json={**FACTURA, 'numero': '9', 'recepciones': [str(uuid.uuid4())]}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'recepción inexistente'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM agr_liquidacion WHERE empresa_id = %s', (e['id'],)) == [(1,)]


def test_datos_invalidos_422_sin_permiso_403_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    m = agro.preparar_liquidacion(url_admin_bd, cliente, e, t)
    rec = _del_acopiador(cliente, t, m)
    base = {**FACTURA, 'recepciones': [rec['id']]}
    for cuerpo in ({**base, 'productor_documento': '41234567'}, {**base, 'comprobante': '03'}, {**base, 'serie': 'E01'}, {**base, 'numero': '123456789'},
                   {**base, 'recepciones': []}, {**base, 'recepciones': [rec['id'], rec['id']]}, {**base, 'recepciones': ['x']}, {**base, 'afectacion': 'inafecto'},
                   {**base, 'detraccion_codigo': '32'}, {**base, 'x': 1}, {**base, 'serie': "E'--"}):
        r = cliente.post(URL, json=cuerpo, headers=cabecera(t))
        assert (r.status_code, r.json()['codigo']) == (422, 'DATOS'), cuerpo
    r = cliente.post(URL, json={**base, 'detraccion_codigo': '999'}, headers=cabecera(t))
    assert (r.status_code, r.json()['mensaje']) == (422, 'el código de detracción 999 no existe o no está vigente')
    r = cliente.post(URL, json=base, headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))))
    assert (r.status_code, r.json()['codigo']) == (403, 'NX011')
    assert cliente.post(URL, json=base).status_code == 401
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM agr_liquidacion WHERE empresa_id = %s', (e['id'],)) == [(0,)]
