"""Utilidad: factura de venta cobrada con percepción del IGV (2 %), que Tesorería informa a Ventas para el comprobante de percepción.
Es preparación: las pruebas del comprobante de percepción no prueban el cobro."""
from tests.integration.utils.datos import cabecera


def cobro_con_percepcion(cliente, t: str, m: dict, cuenta_id: str, numero: str = '45', fecha: str = '2026-11-30', percepcion: str = '23.60') -> dict:
    """Factura F001-numero por S/ 1,180 (m: maestros de ventas) cobrada con la percepción; devuelve el cobro de Tesorería."""
    f = cliente.post('/api/ventas', headers=cabecera(t), json={'tipo': '01', 'cliente_id': m['cliente'], 'serie': 'F001', 'numero': numero, 'fecha_emision': '2026-11-10',
                                                               'lineas': [{'item_id': m['servicio'], 'cantidad': '1', 'base': '1000.00'}]})
    assert f.status_code == 201, f.text
    importe = format(1180 + float(percepcion), '.2f')
    r = cliente.post('/api/tesoreria/cobros', headers=cabecera(t), json={'cuenta_id': cuenta_id, 'documento_id': f.json()['id'], 'fecha': fecha, 'importe': importe,
                                                                         'percepcion': percepcion})
    assert r.status_code == 201, r.text
    return r.json()


def retencion_aceptada(cliente, t: str, url: str, e: dict, numero: str = '123') -> dict:
    """D-255: comprobante de retención R001 de un pago con retención, aceptado por SUNAT (la CDR se simula). Requiere el emisor configurado."""
    from tests.integration.utils import compras, tesoreria
    from tests.integration.utils.datos import ejecutar
    from tests.integration.utils.retenciones import pago_con_retencion
    m = compras.maestros(url, e)
    p = pago_con_retencion(cliente, t, m, tesoreria.cuenta(url, e, 'BCPR', saldo_inicial='5000'), numero)
    r = cliente.post('/api/ventas/retenciones', headers=cabecera(t), json={'serie': 'R001', 'pagos': [p['id']]})
    assert r.status_code == 201, r.text
    ejecutar(url, "UPDATE venta_retencion SET estado = 'aceptado', codigo = '0', cdr = 'cdr', intentos = 1, enviado_en = clock_timestamp() WHERE id = %s RETURNING 1",
             (r.json()['id'],))
    return {**r.json(), 'pago_id': p['id']}


def percepcion_aceptada(cliente, t: str, url: str, e: dict) -> dict:
    """D-255: comprobante de percepción P001 de un cobro con percepción a un cliente propio (RUC 20100047218), aceptado por SUNAT (la CDR
    se simula). Arma su rubro y su servicio para convivir con los maestros de compras. Requiere el emisor configurado."""
    from tests.integration.utils import tesoreria
    from tests.integration.utils.datos import ejecutar
    rubro = ejecutar(url, """WITH r AS (INSERT INTO rubro (empresa_id, codigo, nombre, afecta_almacen, metodo_valuacion) VALUES (%s,'SRVP','Servicios percibidos',false,'promedio')
                                       RETURNING id)
                             INSERT INTO rubro_cuenta (empresa_id, rubro_id, cuenta_venta) SELECT %s, id, '703201' FROM r RETURNING rubro_id::text""", (e['id'], e['id']))[0][0]
    item = ejecutar(url, """INSERT INTO item (empresa_id, codigo, descripcion, tipo, unidad_base, rubro_id) VALUES (%s,'SRV-PER','Servicio percibido','servicio','ZZ',%s)
                            RETURNING id::text""", (e['id'], rubro))[0][0]
    cli = ejecutar(url, "INSERT INTO tercero (empresa_id, tipo_documento, numero_documento, nombre, es_cliente) VALUES (%s,'6','20100047218','Cliente Percibido S.A.A.',true) RETURNING id::text",
                   (e['id'],))[0][0]
    c = cobro_con_percepcion(cliente, t, {'cliente': cli, 'servicio': item}, tesoreria.cuenta(url, e, 'BCPP'))
    r = cliente.post('/api/ventas/percepciones', headers=cabecera(t), json={'serie': 'P001', 'regimen': '01', 'cobros': [c['id']]})
    assert r.status_code == 201, r.text
    ejecutar(url, "UPDATE venta_percepcion SET estado = 'aceptado', codigo = '0', cdr = 'cdr', intentos = 1, enviado_en = clock_timestamp() WHERE id = %s RETURNING 1",
             (r.json()['id'],))
    return {**r.json(), 'cobro_id': c['id']}
