import uuid

from tests.integration.utils import agro
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol


def test_al_cierre_del_mes_el_costo_de_la_campana_pasa_a_la_23_o_la_35(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    m = agro.campo(url_admin_bd, cliente, e, t)
    agro.vale_campana(cliente, t, m)
    r = cliente.post('/api/agro/campanas/proceso', json={'fecha': '2026-12-31'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (201, {'registro': 'PCA-1', 'fecha': '2026-12-31', 'campanas': [
        {'campana_id': m['campana'], 'campana': '2026', 'lote_campo': 'L-01', 'clase': 'transitorio', 'importe': '1110.00', 'en_proceso': '1110.00'}]})
    assert ejecutar(url_admin_bd, """SELECT c.codigo, l.cargo::text, l.abono::text FROM asiento a JOIN asiento_linea l ON l.empresa_id = a.empresa_id AND l.asiento_id = a.id
                                     JOIN cuenta c ON c.id = l.cuenta_id JOIN evento v ON v.id = a.evento_id
                                     WHERE v.tipo = 'agro.campana_proceso' AND a.empresa_id = %s ORDER BY l.orden""", (e['id'],)) == [
        ('231101', '1110.00', '0.00'), ('713101', '0.00', '1110.00')]
    r = cliente.post('/api/agro/campanas/proceso', json={'fecha': '2026-12-31'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'SIN_CAMBIOS', 'mensaje': 'la 23 y la 35 ya están iguales al costo de las campañas en curso'})
    assert ejecutar(url_admin_bd, 'SELECT count(*), sum(importe)::text FROM agr_campana_proceso WHERE empresa_id = %s', (e['id'],)) == [(1, '1110.00')]


def test_la_plantacion_permanente_va_a_la_352201(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    m = agro.campo(url_admin_bd, cliente, e, t)
    ejecutar(url_admin_bd, "UPDATE agr_lote_campo SET cultivo = 'permanente' WHERE id = %s RETURNING id", (m['lote'],))
    agro.vale_campana(cliente, t, m)
    r = cliente.post('/api/agro/campanas/proceso', json={'fecha': '2026-12-31'}, headers=cabecera(t))
    assert (r.status_code, r.json()['campanas'][0]['clase']) == (201, 'permanente')
    assert ejecutar(url_admin_bd, """SELECT c.codigo, l.cargo::text FROM asiento a JOIN asiento_linea l ON l.empresa_id = a.empresa_id AND l.asiento_id = a.id
                                     JOIN cuenta c ON c.id = l.cuenta_id JOIN evento v ON v.id = a.evento_id
                                     WHERE v.tipo = 'agro.campana_proceso' AND a.empresa_id = %s AND l.cargo > 0""", (e['id'],)) == [('352201', '1110.00')]


def test_sin_permiso_403_sin_modulo_403(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.post('/api/agro/campanas/proceso', json={'fecha': '2026-12-31'}, headers=cabecera(token(cliente, e['admin'])))
    assert (r.status_code, r.json()) == (403, {'codigo': 'MODULO', 'mensaje': 'la empresa no tiene contratado el módulo Agroexportación'})
    agro.activar(url_admin_bd, e)
    r = cliente.post('/api/agro/campanas/proceso', json={'fecha': '2026-12-31'}, headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))))
    assert (r.status_code, r.json()['codigo']) == (403, 'NX011')
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM agr_campana_proceso WHERE empresa_id = %s', (e['id'],)) == [(0,)]


def test_datos_invalidos_responden_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.post('/api/agro/campanas/proceso', json={'fecha': "2026-12-31'; --", 'extra': '<script>'}, headers=cabecera(token(cliente, e['admin'])))
    assert [x['campo'] for x in r.json()['detalle']] == ['fecha', 'extra']


def test_sin_token_responde_401(cliente):
    r = cliente.post('/api/agro/campanas/proceso', json={'fecha': str(uuid.uuid4())})
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
