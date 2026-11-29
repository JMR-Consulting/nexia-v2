import uuid

from tests.integration.utils import compras, confeccion
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token

RUC = '20512345671'


def test_controla_la_factura_del_taller_contra_las_prendas_devueltas(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    o = confeccion.orden(cliente, url_admin_bd, e, t)
    m = compras.maestros(url_admin_bd, e, RUC)
    s = cliente.post(f"/api/confeccion/ordenes/{o['id']}/subcontratos", headers=cabecera(t), json={'ruc': RUC, 'servicio': 'Bordado de logo', 'precio': '0.3500'}).json()
    sid = s['subcontratos'][0]['id']
    cliente.post(f'/api/confeccion/subcontratos/{sid}/envios', headers=cabecera(t), json={'fecha': '2026-11-29', 'cantidad': 600, 'guia': 'T001-15'})
    cliente.post(f'/api/confeccion/subcontratos/{sid}/recepciones', headers=cabecera(t), json={'fecha': '2026-12-02', 'buenas': 580, 'defectuosas': 10, 'guia': 'EG01-88'})
    # el taller factura 600 prendas a S/ 0.35 cargadas a la orden en Compras
    objeto = ejecutar(url_admin_bd, 'SELECT objeto_costo_id::text FROM conf_orden WHERE documento_id = %s', (o['id'],))[0][0]
    r = cliente.post('/api/compras', headers=cabecera(t), json={'tipo': '01', 'proveedor_id': m['proveedor'], 'serie': 'F001', 'numero': '321', 'fecha_emision': '2026-12-03',
                     'lineas': [{'item_id': m['servicio'], 'cantidad': '600', 'base': '210.00', 'centro_costo': 'ADM', 'objeto_id': objeto}]})
    assert r.status_code == 201
    r = cliente.get(f"/api/confeccion/ordenes/{o['id']}/subcontratos", headers=cabecera(t))
    x = r.json()
    assert (r.status_code, x['talleres'], x['facturas']) == (200, [{'ruc': RUC, 'taller': 'Proveedor S.A.C.', 'recibidas': 580, 'valor_recibido': '203.00',
        'facturado': '210.00', 'por_facturar': '0.00', 'alertas': ['facturó S/ 7.00 más que lo recibido al precio pactado', 'facturó 600 prendas y devolvió 580 buenas',
                                                                    'tiene 10 prendas de la orden en su poder']}],
        [{'ruc': RUC, 'taller': 'Proveedor S.A.C.', 'comprobante': 'F001-321', 'fecha': '2026-12-03', 'cantidad': '600.000000', 'importe': '210.00'}])
    assert (x['subcontratos'][0]['en_taller'], [y['tipo'] for y in x['subcontratos'][0]['movimientos']]) == (10, ['envio', 'recepcion'])


def test_orden_inexistente_responde_404(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    r = cliente.get(f'/api/confeccion/ordenes/{uuid.uuid4()}/subcontratos', headers=cabecera(token(cliente, e['admin'])))
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'orden de servicio inexistente'})


def test_sin_token_responde_401(cliente):
    r = cliente.get(f'/api/confeccion/ordenes/{uuid.uuid4()}/subcontratos')
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
