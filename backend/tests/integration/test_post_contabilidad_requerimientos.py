import uuid

from tests.integration.utils.compras import maestros
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol

URL = '/api/contabilidad/requerimientos'
REQ = {'tipo': 'requerimiento', 'numero': '0222260009008', 'notificacion': '2026-12-03', 'plazo_habiles': 4, 'materia': 'IGV 2025: sustento del crédito fiscal',
       'responsable': 'Contador general'}


def test_registra_con_el_plazo_en_dias_habiles_y_cruza_la_lista_con_el_indice(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    m = maestros(url_admin_bd, e, ruc='20100047218')
    assert cliente.post('/api/compras', headers=cabecera(t), json={'tipo': '01', 'proveedor_id': m['proveedor'], 'serie': 'F001', 'numero': '77', 'fecha_emision': '2026-11-10',
                        'lineas': [{'item_id': m['servicio'], 'cantidad': '1', 'base': '1000.00', 'centro_costo': 'ADM'}]}).status_code == 201
    r = cliente.post(URL, json={**REQ, 'comprobantes': [{'ruc': '20100047218', 'comprobante': 'F001-77'}, {'ruc': '20100047218', 'comprobante': 'F001-78'}]}, headers=cabecera(t))
    x = r.json()
    # notificado el jueves 3/12/2026: vie 4, lun 7, (8 y 9 feriados), jue 10, vie 11 → 4 días hábiles vencen el 11/12/2026
    assert (r.status_code, {k: v for k, v in x.items() if k not in ('id', 'comprobantes', 'dias_habiles', 'semaforo')}) == (201, {
        'tipo': 'requerimiento', 'numero': '0222260009008', 'notificacion': '2026-12-03', 'plazo_habiles': 4, 'vencimiento': '2026-12-11', 'materia': 'IGV 2025: sustento del crédito fiscal',
        'responsable': 'Contador general', 'prorroga': None, 'motivo_prorroga': None, 'presentado': None, 'escrito': None, 'pedidos': 2, 'vence': '2026-12-11',
        'registrados': 1, 'completos': 0})
    assert x['comprobantes'] == [
        {'ruc': '20100047218', 'comprobante': 'F001-77', 'documento_id': x['comprobantes'][0]['documento_id'], 'lado': 'compra', 'tercero': 'Proveedor S.A.C.', 'periodo': '2026-11',
         'total': '1180.00', 'sustentos': 0, 'faltantes': ['orden_compra', 'guia_remitente', 'constancia_pago']},
        {'ruc': '20100047218', 'comprobante': 'F001-78', 'documento_id': None, 'lado': None, 'tercero': None, 'periodo': None, 'total': None, 'sustentos': 0, 'faltantes': []}]
    assert ejecutar(url_admin_bd, 'SELECT numero, vencimiento::text FROM ctb_requerimiento WHERE empresa_id = %s', (e['id'],)) == [('0222260009008', '2026-12-11')]


def test_con_el_vencimiento_que_fija_sunat(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.post(URL, json={**REQ, 'plazo_habiles': None, 'vencimiento': '2026-12-18'}, headers=cabecera(token(cliente, e['admin'])))
    assert (r.status_code, r.json()['vencimiento'], r.json()['plazo_habiles'], r.json()['comprobantes']) == (201, '2026-12-18', None, [])


def test_numero_repetido_409_y_cuerpo_invalido_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    assert cliente.post(URL, json=REQ, headers=cabecera(t)).status_code == 201
    r = cliente.post(URL, json=REQ, headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'EXISTE', 'mensaje': 'el requerimiento 0222260009008 ya está registrado'})
    par = {'ruc': '20100047218', 'comprobante': 'F001-77'}
    for cambio in ({'tipo': 'citacion'}, {'numero': 'ab'}, {'plazo_habiles': 0}, {'plazo_habiles': None}, {'vencimiento': '2026-12-20'},
                   {'plazo_habiles': None, 'vencimiento': '2026-12-01'}, {'materia': 'IG'}, {'comprobantes': [par, par]},
                   {'comprobantes': [{'ruc': '2010', 'comprobante': 'F001-77'}]}, {'comprobantes': [{'ruc': '20100047218', 'comprobante': "F001-77' OR 1=1"}]}, {'x': 1}):
        r = cliente.post(URL, json={**REQ, 'numero': '0222260009009', **cambio}, headers=cabecera(t))
        assert (r.status_code, r.json()['codigo']) == (422, 'DATOS'), cambio
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM ctb_requerimiento WHERE empresa_id = %s', (e['id'],)) == [(1,)]


def test_consulta_403_sin_modulo_403_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.post(URL, json=REQ, headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))))
    assert r.status_code == 403
    f = empresa(url_admin_bd, edicion='confeccion')
    r = cliente.post(URL, json=REQ, headers=cabecera(token(cliente, f['admin'])))
    assert (r.status_code, r.json()) == (403, {'codigo': 'MODULO', 'mensaje': 'la empresa no tiene contratado el módulo Contabilidad'})
    assert cliente.post(URL, json=REQ).status_code == 401
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM ctb_requerimiento WHERE empresa_id IN (%s, %s)', (e['id'], f['id'])) == [(0,)]
    assert uuid.UUID(e['id'])
