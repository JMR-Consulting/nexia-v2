"""GET /api/contabilidad/auditoria/fehaciencia/{contribuyente}: expediente de fehaciencia por proveedor del contribuyente (D-267)."""
from tests.integration.utils.datos import cabecera, empresa, token

URL = '/api/contabilidad/auditoria/fehaciencia/{}'
DOCUMENTOS = [{'codigo': 'comprobante', 'nombre': 'Comprobante de pago y su registro'}, {'codigo': 'orden', 'nombre': 'Orden de compra o de servicio'},
              {'codigo': 'contrato', 'nombre': 'Contrato o cotización aceptada'}, {'codigo': 'guia', 'nombre': 'Guía de remisión (remitente y transportista)'},
              {'codigo': 'almacen', 'nombre': 'Ingreso a almacén o kárdex'}, {'codigo': 'pago', 'nombre': 'Medio de pago bancarizado'},
              {'codigo': 'coordinacion', 'nombre': 'Correos o mensajes de coordinación'},
              {'codigo': 'prestacion', 'nombre': 'Evidencia de la prestación (fotos, informes, fichas de producción)'}]


def test_lista_por_proveedor_solo_del_contribuyente_y_de_la_empresa(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    marca = '/api/contabilidad/auditoria/fehaciencia/{}/{}/{}'
    assert cliente.get(URL.format('20601234567'), headers=cabecera(t)).json() == {'documentos': DOCUMENTOS, 'proveedores': []}
    for ruc, doc, a, nombre in (('20555555551', 'prestacion', True, 'Servicios Norte'), ('20555555551', 'comprobante', True, None),
                                ('10456789012', 'pago', False, 'Juan Taller')):
        cliente.put(marca.format('20601234567', ruc, doc), headers=cabecera(t), json={'archivado': a, 'proveedor': nombre})
    cliente.put(marca.format('20609876543', '20555555551', 'orden'), headers=cabecera(t), json={'archivado': True})
    cliente.put(marca.format('20601234567', '20555555551', 'orden'), headers=cabecera(token(cliente, empresa(url_admin_bd)['admin'])), json={'archivado': True})
    r = cliente.get(URL.format('20601234567'), headers=cabecera(t))
    assert (r.status_code, r.json()) == (200, {'documentos': DOCUMENTOS, 'proveedores': [
        {'ruc': '10456789012', 'proveedor': 'Juan Taller', 'archivados': [], 'faltan': [d['codigo'] for d in DOCUMENTOS]},
        {'ruc': '20555555551', 'proveedor': 'Servicios Norte', 'archivados': ['comprobante', 'prestacion'],
         'faltan': ['orden', 'contrato', 'guia', 'almacen', 'pago', 'coordinacion']}]})


def test_ruc_invalido_sin_modulo_y_sin_token(cliente, url_admin_bd):
    t = token(cliente, empresa(url_admin_bd)['admin'])
    assert cliente.get(URL.format('2060123456X'), headers=cabecera(t)).status_code == 422
    assert cliente.get(URL.format("20601234567' OR 1=1"), headers=cabecera(t)).status_code == 422
    r = cliente.get(URL.format('20601234567'), headers=cabecera(token(cliente, empresa(url_admin_bd, edicion='confeccion')['admin'])))
    assert (r.status_code, r.json()['codigo']) == (403, 'MODULO')
    assert cliente.get(URL.format('20601234567')).status_code == 401
    assert cliente.get(URL.format('20601234567'), headers={'Authorization': 'Bearer falso'}).status_code == 401
