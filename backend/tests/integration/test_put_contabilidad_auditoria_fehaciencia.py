"""PUT /api/contabilidad/auditoria/fehaciencia/{contribuyente}/{ruc}/{documento}: marca un documento del expediente del proveedor (D-267)."""
from tests.integration.utils.datos import (
    cabecera,
    ejecutar,
    empresa,
    token,
    usuario_con_rol,
)

URL = '/api/contabilidad/auditoria/fehaciencia/{}/{}/{}'
CONTRIBUYENTE, OTRO, PROVEEDOR = '20601234567', '20609876543', '10456789012'


def test_marca_desmarca_y_guarda_por_contribuyente_sin_tocar_otros(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    r = cliente.put(URL.format(CONTRIBUYENTE, PROVEEDOR, 'comprobante'), headers=cabecera(t), json={'archivado': True, 'proveedor': 'Taller Pérez'})
    assert (r.status_code, r.json()) == (200, {'ruc': PROVEEDOR, 'proveedor': 'Taller Pérez', 'archivados': ['comprobante'],
                                               'faltan': ['orden', 'contrato', 'guia', 'almacen', 'pago', 'coordinacion', 'prestacion']})
    cliente.put(URL.format(CONTRIBUYENTE, PROVEEDOR, 'pago'), headers=cabecera(t), json={'archivado': True})
    cliente.put(URL.format(OTRO, PROVEEDOR, 'guia'), headers=cabecera(t), json={'archivado': True, 'proveedor': 'Taller Pérez'})
    r = cliente.put(URL.format(CONTRIBUYENTE, PROVEEDOR, 'comprobante'), headers=cabecera(t), json={'archivado': False})
    assert (r.status_code, r.json()) == (200, {'ruc': PROVEEDOR, 'proveedor': 'Taller Pérez', 'archivados': ['pago'],
                                               'faltan': ['comprobante', 'orden', 'contrato', 'guia', 'almacen', 'coordinacion', 'prestacion']})
    assert ejecutar(url_admin_bd, 'SELECT contribuyente, ruc, documento, archivado, proveedor FROM ctb_fehaciencia WHERE empresa_id = %s ORDER BY 1, 3', (e['id'],)) == [
        (CONTRIBUYENTE, PROVEEDOR, 'comprobante', False, 'Taller Pérez'), (CONTRIBUYENTE, PROVEEDOR, 'pago', True, None),
        (OTRO, PROVEEDOR, 'guia', True, 'Taller Pérez')]


def test_otra_empresa_no_ve_ni_pisa_lo_marcado(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    cliente.put(URL.format(CONTRIBUYENTE, PROVEEDOR, 'orden'), headers=cabecera(token(cliente, e['admin'])), json={'archivado': True})
    f = empresa(url_admin_bd)
    r = cliente.put(URL.format(CONTRIBUYENTE, PROVEEDOR, 'orden'), headers=cabecera(token(cliente, f['admin'])), json={'archivado': False, 'proveedor': "<b>X</b>'; DROP"})
    assert (r.status_code, r.json()['archivados'], r.json()['proveedor']) == (200, [], "<b>X</b>'; DROP")
    assert ejecutar(url_admin_bd, 'SELECT empresa_id::text, archivado FROM ctb_fehaciencia WHERE ruc = %s AND empresa_id IN (%s, %s) ORDER BY archivado',
                    (PROVEEDOR, e['id'], f['id'])) == [(f['id'], False), (e['id'], True)]


def test_datos_invalidos_permisos_modulo_y_token(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    for url, cuerpo in ((URL.format('2060123456', PROVEEDOR, 'orden'), {'archivado': True}), (URL.format(CONTRIBUYENTE, 'ABC', 'orden'), {'archivado': True}),
                        (URL.format(CONTRIBUYENTE, PROVEEDOR, 'factura'), {'archivado': True}), (URL.format(CONTRIBUYENTE, PROVEEDOR, 'orden'), {}),
                        (URL.format(CONTRIBUYENTE, PROVEEDOR, 'orden'), {'archivado': 'quizá'}),
                        (URL.format(CONTRIBUYENTE, PROVEEDOR, 'orden'), {'archivado': True, 'proveedor': 'x' * 201}),
                        (URL.format(CONTRIBUYENTE, PROVEEDOR, 'orden'), {'archivado': True, 'otro': 1})):
        assert cliente.put(url, headers=cabecera(t), json=cuerpo).status_code == 422, (url, cuerpo)
    r = cliente.put(URL.format(CONTRIBUYENTE, PROVEEDOR, 'orden'), headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))), json={'archivado': True})
    assert (r.status_code, r.json()['codigo']) == (403, 'NX011')
    r = cliente.put(URL.format(CONTRIBUYENTE, PROVEEDOR, 'orden'), headers=cabecera(token(cliente, empresa(url_admin_bd, edicion='confeccion')['admin'])), json={'archivado': True})
    assert (r.status_code, r.json()) == (403, {'codigo': 'MODULO', 'mensaje': 'la empresa no tiene contratado el módulo Contabilidad'})
    assert cliente.put(URL.format(CONTRIBUYENTE, PROVEEDOR, 'orden'), json={'archivado': True}).status_code == 401
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM ctb_fehaciencia WHERE empresa_id = %s', (e['id'],)) == [(0,)]
