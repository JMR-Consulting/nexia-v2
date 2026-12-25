import uuid
from datetime import datetime
from zoneinfo import ZoneInfo

from tests.integration.utils import almacenes
from tests.integration.utils.compras import lineas_asiento
from tests.integration.utils.cpe import aceptada, baja_aceptada, configurar_emisor, venta
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol
from tests.integration.utils.ventas import maestros

# la reversión va con la fecha de la comunicación (hoy en Lima): la empresa abre los periodos de este año
HOY = datetime.now(ZoneInfo('America/Lima')).date().isoformat()
ASIENTO = 'SELECT a.id FROM asiento a JOIN venta_baja_linea l ON l.documento_id = a.documento_id WHERE l.baja_id = %s AND l.venta_id = %s'


def _baja(cliente, t, documentos) -> dict:
    r = cliente.post('/api/ventas/cpe/bajas', headers=cabecera(t), json={'documentos': documentos})
    assert r.status_code == 201, r.text
    return r.json()


def test_la_baja_aceptada_revierte_la_factura_con_el_asiento_espejo_y_anula_la_cuenta_por_cobrar(cliente, url_admin_bd):
    e = empresa(url_admin_bd, anio=int(HOY[:4]))
    m = maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    configurar_emisor(cliente, t)
    f = venta(cliente, t, m, fecha_emision=HOY)
    queda = venta(cliente, t, m, numero='2', fecha_emision=HOY)
    aceptada(cliente, t, url_admin_bd, f['id'])
    b = _baja(cliente, t, [{'venta_id': f['id'], 'motivo': 'Error en el RUC del cliente'}])
    baja_aceptada(url_admin_bd, b['id'])
    otras = ejecutar(url_admin_bd, 'SELECT count(*), sum(l.cargo)::text FROM asiento a JOIN asiento_linea l ON l.asiento_id = a.id WHERE a.empresa_id = %s', (e['id'],))
    r = cliente.post(f"/api/ventas/cpe/bajas/{b['id']}/aplicar", headers=cabecera(t))
    x = r.json()
    assert (r.status_code, x) == (200, {**b, 'estado': 'aceptado', 'ticket': '1703154974517', 'codigo': '0', 'aplicada': True, 'intentos': 1,
                                        'enviado_en': x['enviado_en'], 'consultado_en': x['consultado_en'],
                                        'lineas': [{**b['lineas'][0], 'documento': 'BJV-1'}]})
    asiento = ejecutar(url_admin_bd, ASIENTO, (b['id'], f['id']))[0][0]
    assert lineas_asiento(url_admin_bd, asiento) == [('121201', '0.00', '1180.00', None), ('401111', '180.00', '0.00', None), ('703201', '1000.00', '0.00', None)]
    assert ejecutar(url_admin_bd, 'SELECT a.fecha::text, a.glosa FROM asiento a WHERE a.id = %s', (asiento,)) == [(HOY, 'Baja de Factura F001-1 · Cliente S.A.C.')]
    # la cuenta por cobrar de la factura queda en cero y la otra factura no cambia
    assert ejecutar(url_admin_bd, """SELECT sum(total * signo)::text FROM tes_documento WHERE empresa_id = %s AND (id = %s OR referencia_id = %s)""",
                    (e['id'], f['id'], f['id'])) == [('0.00',)]
    assert ejecutar(url_admin_bd, 'SELECT total::text, signo, referencia_id FROM tes_documento WHERE id = %s', (queda['id'],)) == [('1180.00', 1, None)]
    assert cliente.get('/api/controles/cartera', params={'fecha': HOY, 'solo_diferencias': 'true'}, headers=cabecera(t)).json()['diferencias'] == 0
    # los asientos anteriores no cambian; la baja suma un asiento de tres líneas
    assert ejecutar(url_admin_bd, 'SELECT count(*), sum(l.cargo)::text FROM asiento a JOIN asiento_linea l ON l.asiento_id = a.id WHERE a.empresa_id = %s AND a.id <> %s',
                    (e['id'], asiento)) == otras
    r = cliente.post(f"/api/ventas/cpe/bajas/{b['id']}/aplicar", headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'ESTADO', 'mensaje': 'la comunicación ya se aplicó'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM asiento a JOIN venta_baja_linea l ON l.documento_id = a.documento_id WHERE l.baja_id = %s', (b['id'],)) == [(1,)]


def test_con_almacenes_el_bien_reingresa_al_costo_con_que_salio_y_se_extorna_el_costo_de_ventas(cliente, url_admin_bd):
    e = empresa(url_admin_bd, anio=int(HOY[:4]))
    m = almacenes.maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    configurar_emisor(cliente, t)
    almacenes.comprar(cliente, t, m, '10', '500.00', '1', HOY)
    f = cliente.post('/api/ventas', headers=cabecera(t), json={'tipo': '01', 'cliente_id': m['cliente'], 'serie': 'F001', 'numero': '1', 'fecha_emision': HOY,
                     'lineas': [{'item_id': m['mochila'], 'cantidad': '4', 'base': '400.00', 'almacen': 'PRINCIPAL'}]}).json()
    almacenes.comprar(cliente, t, m, '10', '800.00', '2', HOY)
    aceptada(cliente, t, url_admin_bd, f['id'])
    b = _baja(cliente, t, [{'venta_id': f['id'], 'motivo': 'Pedido anulado antes de la entrega'}])
    baja_aceptada(url_admin_bd, b['id'])
    r = cliente.post(f"/api/ventas/cpe/bajas/{b['id']}/aplicar", headers=cabecera(t))
    assert (r.status_code, r.json().get('aplicada'), r.json().get('mensaje')) == (200, True, None)
    doc = ejecutar(url_admin_bd, 'SELECT documento_id FROM venta_baja_linea WHERE baja_id = %s', (b['id'],))[0][0]
    assert ejecutar(url_admin_bd, 'SELECT tipo, cantidad_base::text, costo_total::text, fecha::text FROM movimiento_inventario WHERE documento_id = %s', (doc,)) == [
        ('ingreso', '4.000000', '200.00', HOY)]
    assert lineas_asiento(url_admin_bd, ejecutar(url_admin_bd, ASIENTO, (b['id'], f['id']))[0][0]) == [
        ('121201', '0.00', '472.00', None), ('401111', '72.00', '0.00', None), ('701111', '400.00', '0.00', None), ('201111', '200.00', '0.00', None),
        ('691111', '0.00', '200.00', None)]
    assert ejecutar(url_admin_bd, """SELECT sum(CASE WHEN tipo IN ('venta','consumo') THEN -cantidad_base ELSE cantidad_base END)::text FROM movimiento_inventario
                                     WHERE empresa_id = %s""", (e['id'],)) == [('20.000000',)]
    assert [x['diferencia'] for x in cliente.get('/api/conciliacion', params={'periodo': HOY[:7]}, headers=cabecera(t)).json() if x['clave'] == '201111'] == ['0.00']


def test_la_baja_de_la_nota_de_credito_devuelve_la_cuenta_por_cobrar(cliente, url_admin_bd):
    e = empresa(url_admin_bd, anio=int(HOY[:4]))
    m = maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    configurar_emisor(cliente, t)
    f = venta(cliente, t, m, fecha_emision=HOY)
    nota = venta(cliente, t, m, tipo='07', serie='FC01', numero='1', fecha_emision=HOY, referencia_id=f['id'], motivo='04', lineas=[{'item_id': m['servicio'], 'cantidad': '1', 'base': '100.00'}])
    aceptada(cliente, t, url_admin_bd, nota['id'])
    b = _baja(cliente, t, [{'venta_id': nota['id'], 'motivo': 'Descuento no acordado'}])
    baja_aceptada(url_admin_bd, b['id'])
    r = cliente.post(f"/api/ventas/cpe/bajas/{b['id']}/aplicar", headers=cabecera(t))
    assert (r.status_code, r.json()['lineas'][0]['documento']) == (200, 'BJV-1')
    assert lineas_asiento(url_admin_bd, ejecutar(url_admin_bd, ASIENTO, (b['id'], nota['id']))[0][0]) == [
        ('706101', '0.00', '100.00', None), ('401111', '0.00', '18.00', None), ('121201', '118.00', '0.00', None)]
    assert ejecutar(url_admin_bd, 'SELECT sum(total * signo)::text FROM tes_documento WHERE empresa_id = %s', (e['id'],)) == [('1180.00',)]
    assert cliente.get('/api/controles/cartera', params={'fecha': HOY, 'solo_diferencias': 'true'}, headers=cabecera(t)).json()['diferencias'] == 0


def test_solo_se_aplica_la_aceptada_por_sunat(cliente, url_admin_bd):
    e = empresa(url_admin_bd, anio=int(HOY[:4]))
    m = maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    configurar_emisor(cliente, t)
    f = venta(cliente, t, m, fecha_emision=HOY)
    aceptada(cliente, t, url_admin_bd, f['id'])
    b = _baja(cliente, t, [{'venta_id': f['id'], 'motivo': 'Error'}])
    r = cliente.post(f"/api/ventas/cpe/bajas/{b['id']}/aplicar", headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'ESTADO', 'mensaje': 'la comunicación está firmado: solo se aplica la que SUNAT aceptó'})
    ejecutar(url_admin_bd, "UPDATE venta_baja SET estado = 'rechazado', codigo = '2323' WHERE id = %s RETURNING 1", (b['id'],))
    r = cliente.post(f"/api/ventas/cpe/bajas/{b['id']}/aplicar", headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'ESTADO', 'mensaje': 'la comunicación está rechazado: solo se aplica la que SUNAT aceptó'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM tes_documento WHERE empresa_id = %s', (e['id'],)) == [(1,)]
    # rechazada, la factura puede ir en una nueva comunicación
    assert cliente.post('/api/ventas/cpe/bajas', headers=cabecera(t), json={'documentos': [{'venta_id': f['id'], 'motivo': 'Error'}]}).status_code == 201


def test_de_otra_empresa_404_sin_permiso_403_y_sin_token_401(cliente, url_admin_bd):
    a = empresa(url_admin_bd, anio=int(HOY[:4]))
    b = empresa(url_admin_bd, anio=int(HOY[:4]))
    tb = token(cliente, b['admin'])
    configurar_emisor(cliente, tb)
    f = venta(cliente, tb, maestros(url_admin_bd, b), fecha_emision=HOY)
    aceptada(cliente, tb, url_admin_bd, f['id'])
    x = _baja(cliente, tb, [{'venta_id': f['id'], 'motivo': 'Error'}])
    baja_aceptada(url_admin_bd, x['id'])
    r = cliente.post(f"/api/ventas/cpe/bajas/{x['id']}/aplicar", headers=cabecera(token(cliente, a['admin'])))
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'comunicación de baja inexistente'})
    r = cliente.post(f"/api/ventas/cpe/bajas/{x['id']}/aplicar", headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, b['id'], 'consulta'))))
    assert (r.status_code, r.json()) == (403, {'codigo': 'NX011', 'mensaje': 'se requiere el permiso ventas.comprobante.registrar (367)'})
    r = cliente.post(f'/api/ventas/cpe/bajas/{uuid.uuid4()}/aplicar')
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
    assert ejecutar(url_admin_bd, 'SELECT aplicada FROM venta_baja WHERE id = %s', (x['id'],)) == [(False,)]
