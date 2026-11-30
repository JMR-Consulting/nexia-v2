import io
import zipfile

from openpyxl import load_workbook

from tests.integration.utils import expedientes as x
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol

URL = '/api/contabilidad/expedientes/paquete'


def _indice(z: zipfile.ZipFile) -> list[list]:
    hoja = load_workbook(io.BytesIO(z.read('INDICE.xlsx'))).active
    return [[c for c in fila] for fila in hoja.iter_rows(values_only=True)]


def test_paquete_del_periodo_con_una_carpeta_por_comprobante_e_indice(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    c = x.compra(cliente, url_admin_bd, e, t)
    v = x.venta(cliente, url_admin_bd, e, t)
    x.compra(cliente, url_admin_bd, e, t, numero='9', fecha='2026-10-05', m=c['maestros'])
    x.adjuntar(cliente, t, c['id'], 'orden_compra', numero='OC-4501')
    x.adjuntar(cliente, t, c['id'], 'guia_transportista', x.XML, '../guia.xml', numero='T001-55')
    x.adjuntar(cliente, t, v['id'], 'orden_compra', numero='PO-88')
    r = cliente.post(URL, json={'periodo': '2026-11'}, headers=cabecera(t))
    assert (r.status_code, r.headers['content-type'], r.headers['content-disposition']) == (
        200, 'application/zip', f'attachment; filename="expediente_{e["ruc"]}_2026-11.zip"')
    z = zipfile.ZipFile(io.BytesIO(r.content))
    assert z.namelist() == ['2026-11_compra_01_F001-123_20131312955/001_orden_compra_OC-4501_oc.pdf',
                            '2026-11_compra_01_F001-123_20131312955/002_guia_transportista_T001-55_guia.xml',
                            '2026-11_venta_01_F001-88_20100047218/001_orden_compra_PO-88_oc.pdf', 'INDICE.xlsx']
    assert z.read('2026-11_compra_01_F001-123_20131312955/002_guia_transportista_T001-55_guia.xml') == x.XML
    filas = _indice(z)
    assert [f for f in filas if f[0] == '2026-11'] == [
        ['2026-11', 'compra', 'Factura', 'F001-123', '20131312955', 'Proveedor S.A.C.', '2026-11-10', 'PEN', 1180.0, 'confirmado',
         'Orden de compra OC-4501; Guía de remisión transportista T001-55', 'Guía de remisión remitente, Constancia de pago', '2026-11_compra_01_F001-123_20131312955'],
        ['2026-11', 'venta', 'Factura', 'F001-88', '20100047218', 'Cliente S.A.C.', '2026-11-12', 'PEN', 1180.0, 'confirmado', 'Orden de compra PO-88',
         'Guía de remisión remitente', '2026-11_venta_01_F001-88_20100047218']]
    assert ['Comprobantes sin sustento completo: 2 de 2.'] in [[c for c in f if c] for f in filas]


def test_paquete_por_lista_de_sunat_avisa_lo_no_registrado_y_filtra_por_lado(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    c = x.compra(cliente, url_admin_bd, e, t)
    x.venta(cliente, url_admin_bd, e, t)
    r = cliente.post(URL, json={'comprobantes': [{'ruc': '20131312955', 'comprobante': 'F001-123'}, {'ruc': '20131312955', 'comprobante': 'F001-123'},
                                                 {'ruc': '20131312955', 'comprobante': 'E001-7'}]}, headers=cabecera(t))
    z = zipfile.ZipFile(io.BytesIO(r.content))
    filas = _indice(z)
    assert (r.status_code, r.headers['content-disposition'], z.namelist(), [f[3] for f in filas if f[0] == '2026-11']) == (
        200, f'attachment; filename="expediente_{e["ruc"]}_seleccion.zip"', ['INDICE.xlsx'], ['F001-123'])
    assert ['No registrados en NEX.IA: 20131312955 E001-7'] in [[x_ for x_ in f if x_] for f in filas]
    r = cliente.post(URL, json={'periodo': '2026-11', 'lado': 'venta'}, headers=cabecera(t))
    assert (r.status_code, [f[3] for f in _indice(zipfile.ZipFile(io.BytesIO(r.content))) if f[0] == '2026-11']) == (200, ['F001-88'])
    assert c['id']


def test_sin_comprobantes_404_y_cuerpo_invalido_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    r = cliente.post(URL, json={'periodo': '2026-11'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'no hay comprobantes registrados para el paquete'})
    for cuerpo in ({}, {'periodo': '2026-11', 'comprobantes': [{'ruc': '20131312955', 'comprobante': 'F001-1'}]}, {'periodo': '11-2026'},
                   {'comprobantes': []}, {'comprobantes': [{'ruc': '2013131295', 'comprobante': 'F001-1'}]},
                   {'comprobantes': [{'ruc': '20131312955', 'comprobante': '../F001-1'}]}, {'periodo': '2026-11', 'formato': 'pdf'},
                   {'comprobantes': [{'ruc': '20131312955', 'comprobante': 'F001-1'}] * 501}):
        r = cliente.post(URL, json=cuerpo, headers=cabecera(t))
        assert (r.status_code, r.json()['codigo']) == (422, 'DATOS'), str(cuerpo)[:80]


def test_rol_consulta_403_otra_empresa_no_entra_y_sin_token_401(cliente, url_admin_bd):
    otra = empresa(url_admin_bd)
    x.compra(cliente, url_admin_bd, otra, token(cliente, otra['admin']))
    e = empresa(url_admin_bd)
    r = cliente.post(URL, json={'periodo': '2026-11'}, headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))))
    assert r.status_code == 403
    r = cliente.post(URL, json={'periodo': '2026-11'}, headers=cabecera(token(cliente, e['admin'])))
    assert (r.status_code, r.json()['codigo']) == (404, 'NO_EXISTE')
    assert cliente.post(URL, json={'periodo': '2026-11'}).status_code == 401
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM ctb_comprobante WHERE empresa_id = %s', (e['id'],)) == [(0,)]
