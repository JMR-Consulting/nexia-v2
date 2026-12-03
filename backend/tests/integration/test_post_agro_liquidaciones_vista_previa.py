from tests.integration.utils import agro
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol

URL = '/api/agro/liquidaciones/vista-previa'


def test_calcula_sin_registrar_nada(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    m = agro.preparar_liquidacion(url_admin_bd, cliente, e, t)
    rec = agro.aceptada(cliente, t, m)
    r = cliente.post(URL, json={'fecha': '2026-12-03', 'productor_documento': '41234567', 'comprobante': '04', 'serie': 'E001', 'numero': '31', 'afectacion': 'gravado',
                                'detraccion_codigo': '032', 'recepciones': [rec['id']]}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (200, {'productor_documento': '41234567', 'productor': 'Productor Uno', 'comprobante': '04', 'numero': 'E001-31', 'afectacion': 'gravado',
                                               'base': '22200.00', 'igv': '3996.00', 'total': '26196.00', 'igv_retenido': '3996.00', 'a_pagar': '22200.00',
                                               'detraccion_codigo': '032', 'detraccion': '2619.60', 'almacen': None,
                                               'lineas': [{'recepcion': 'TBR-1', 'producto': 'PAP-SEC', 'calibre': 'G', 'categoria': 'EXTRA', 'kilos': '1200.000',
                                                           'precio': '12.5000', 'descuento': None, 'importe': '15000.00'},
                                                          {'recepcion': 'TBR-1', 'producto': 'PAP-SEC', 'calibre': 'M', 'categoria': 'PRIMERA', 'kilos': '600.000',
                                                           'precio': '10.0000', 'descuento': None, 'importe': '6000.00'},
                                                          {'recepcion': 'TBR-1', 'producto': 'PAP-SEC', 'calibre': 'C', 'categoria': 'SEGUNDA', 'kilos': '200.000',
                                                           'precio': '6.0000', 'descuento': None, 'importe': '1200.00'}]})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM agr_liquidacion WHERE empresa_id = %s', (e['id'],)) == [(0,)]
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM documento WHERE empresa_id = %s AND tercero_id IS NOT NULL', (e['id'],)) == [(1,)]


def test_productor_no_registrado_422_sin_permiso_403_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    m = agro.preparar_liquidacion(url_admin_bd, cliente, e, t)
    rec = agro.aceptada(cliente, t, m)
    cuerpo = {'fecha': '2026-12-03', 'productor_documento': '40000001', 'comprobante': '04', 'serie': 'E001', 'numero': '31', 'afectacion': 'gravado', 'recepciones': [rec['id']]}
    r = cliente.post(URL, json=cuerpo, headers=cabecera(t))
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'el productor con documento 40000001 no está registrado en Terceros'})
    r = cliente.post(URL, json=cuerpo, headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))))
    assert (r.status_code, r.json()['codigo']) == (403, 'NX011')
    assert cliente.post(URL, json=cuerpo).status_code == 401
