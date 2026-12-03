import uuid

from tests.integration.utils import agro
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol

URL = '/api/agro/recepciones'


def test_ticket_de_acopio_del_productor_con_su_guia(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = agro.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    r = cliente.post(URL, json={**agro.ACOPIO, 'item_id': m['paprika'], 'guia': 'eg01-125', 'variedad': 'Papri King'}, headers=cabecera(t))
    x = r.json()
    assert (r.status_code, x) == (201, {'id': x['id'], 'registro': 'TBR-1', 'fecha': '2026-12-02', 'origen': 'acopio', 'productor_documento': '41234567',
                                        'productor': 'Productor Uno', 'fundo': None, 'tenencia': None, 'lote_campo': None, 'campana': None, 'item_id': m['paprika'],
                                        'producto': 'PAP-SEC', 'descripcion': 'Páprika seca entera', 'variedad': 'Papri King', 'guia': 'EG01-125', 'placa': 'ABC123',
                                        'envase': 'Sacos', 'envases': 40, 'peso_bruto': '2050.000', 'tara': '50.000', 'neto': '2000.000', 'estado': 'por_evaluar',
                                        'liquidacion': None})
    assert ejecutar(url_admin_bd, """SELECT d.estado, d.tercero_id::text FROM agr_recepcion r JOIN documento d ON d.id = r.documento_id
                                     WHERE r.documento_id = %s""", (x['id'],)) == [('confirmado', m['productor'])]


def test_cosecha_propia_del_lote_alquilado_con_su_campana(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = agro.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    ids = agro.campana(cliente, t, m)
    r = cliente.post(URL, json={'fecha': '2026-09-20', 'origen': 'propio', 'campana_id': ids['campana'], 'item_id': m['paprika'], 'envase': 'Jabas', 'envases': 120,
                                'peso_bruto': '3120.500', 'tara': '120.500'}, headers=cabecera(t))
    x = r.json()
    assert (r.status_code, {k: x[k] for k in ('registro', 'origen', 'productor', 'fundo', 'tenencia', 'lote_campo', 'campana', 'variedad', 'guia', 'neto')}) == (
        201, {'registro': 'TBR-1', 'origen': 'propio', 'productor': None, 'fundo': 'F-01', 'tenencia': 'alquilado', 'lote_campo': 'L-01', 'campana': '2026',
              'variedad': 'Papri King', 'guia': None, 'neto': '3000.000'})
    assert ejecutar(url_admin_bd, 'SELECT fundo_id::text, campana_id::text, tercero_id FROM agr_recepcion WHERE documento_id = %s', (x['id'],)) == [(ids['fundo'], ids['campana'], None)]


def test_guia_repetida_del_productor_409(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = agro.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    agro.recepcion(cliente, t, m)
    r = cliente.post(URL, json={**agro.ACOPIO, 'item_id': m['ajo']}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'DUPLICADO', 'mensaje': 'la guía EG01-125 del productor ya se recibió en TBR-1'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM agr_recepcion WHERE empresa_id = %s', (e['id'],)) == [(1,)]


def test_campana_cerrada_409_otro_cultivo_y_antes_de_la_siembra_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = agro.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    ids = agro.campana(cliente, t, m)
    base = {'fecha': '2026-09-20', 'origen': 'propio', 'campana_id': ids['campana'], 'item_id': m['paprika'], 'envase': 'Jabas', 'envases': 10, 'peso_bruto': '300'}
    r = cliente.post(URL, json={**base, 'item_id': m['ajo']}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'el lote L-01 del fundo F-01 no es de AJO-NAP'})
    r = cliente.post(URL, json={**base, 'fecha': '2026-03-31'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'la cosecha no puede ser anterior a la siembra de la campaña 2026 (2026-04-01)'})
    ejecutar(url_admin_bd, "UPDATE agr_campana SET estado = 'cerrada' WHERE id = %s RETURNING 1", (ids['campana'],))
    r = cliente.post(URL, json=base, headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'ESTADO', 'mensaje': 'la campaña 2026 del lote L-01 está cerrada'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM agr_recepcion WHERE empresa_id = %s', (e['id'],)) == [(0,)]


def test_productor_no_registrado_fundo_ajeno_producto_no_agricola_y_campana_inexistente(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = agro.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    alquilado = agro.fundo(cliente, t)
    r = cliente.post(URL, json={**agro.ACOPIO, 'item_id': m['paprika'], 'productor_documento': '40000001'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'el productor con documento 40000001 no está registrado en Terceros'})
    r = cliente.post(URL, json={**agro.ACOPIO, 'item_id': m['paprika'], 'fundo_id': alquilado['id']}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'el fundo F-01 no es del productor Productor Uno'})
    servicio = agro.producto(url_admin_bd, e, 'SRV-FLETE', 'Flete', 'servicio')
    r = cliente.post(URL, json={**agro.ACOPIO, 'item_id': servicio}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'el ítem SRV-FLETE no es un producto agrícola'})
    r = cliente.post(URL, json={'fecha': '2026-09-20', 'origen': 'propio', 'campana_id': str(uuid.uuid4()), 'item_id': m['paprika'], 'envase': 'Jabas', 'envases': 1,
                                'peso_bruto': '30'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'campaña inexistente'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM agr_recepcion WHERE empresa_id = %s', (e['id'],)) == [(0,)]


def test_pesos_origen_y_campos_invalidos_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = agro.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    base = {**agro.ACOPIO, 'item_id': m['paprika']}
    for cuerpo in ({**base, 'tara': '2050'}, {**base, 'peso_bruto': '0'}, {**base, 'peso_bruto': '1.0001'}, {**base, 'guia': None},
                   {**base, 'productor_documento': None}, {**base, 'campana_id': str(uuid.uuid4())}, {**base, 'origen': 'propio'}, {**base, 'placa': 'AB1'},
                   {**base, 'productor_documento': '1234'}, {**base, 'envases': 0}, {**base, 'x': 1}, {k: v for k, v in base.items() if k != 'envase'},
                   {**base, 'envase': '<b>x</b>' * 5}, {**base, 'guia': "EG'--"}):
        r = cliente.post(URL, json=cuerpo, headers=cabecera(t))
        assert (r.status_code, r.json()['codigo']) == (422, 'DATOS'), cuerpo
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM agr_recepcion WHERE empresa_id = %s', (e['id'],)) == [(0,)]


def test_sin_modulo_403_sin_permiso_403_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = agro.preparar(url_admin_bd, e)
    cuerpo = {**agro.ACOPIO, 'item_id': m['paprika']}
    ejecutar(url_admin_bd, "UPDATE modulo_empresa SET estado = 'suspendido' WHERE empresa_id = %s AND modulo = 'agro' RETURNING 1", (e['id'],))
    r = cliente.post(URL, json=cuerpo, headers=cabecera(token(cliente, e['admin'])))
    assert (r.status_code, r.json()) == (403, {'codigo': 'MODULO', 'mensaje': 'la empresa no tiene contratado el módulo Agroexportación'})
    ejecutar(url_admin_bd, "UPDATE modulo_empresa SET estado = 'activo' WHERE empresa_id = %s AND modulo = 'agro' RETURNING 1", (e['id'],))
    r = cliente.post(URL, json=cuerpo, headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))))
    assert (r.status_code, r.json()['codigo']) == (403, 'NX011')
    assert cliente.post(URL, json=cuerpo).status_code == 401
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM agr_recepcion WHERE empresa_id = %s', (e['id'],)) == [(0,)]
