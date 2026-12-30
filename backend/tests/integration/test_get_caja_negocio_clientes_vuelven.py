"""GET /api/caja-negocio/clientes/vuelven: cada cuánto viene cada cliente, quién ya debe volver y su mensaje de WhatsApp (D-265)."""
from tests.integration.utils import caja_negocio
from tests.integration.utils.datos import (
    cabecera,
    ejecutar,
    empresa,
    token,
)

URL = '/api/caja-negocio/clientes/vuelven'


def test_calcula_la_frecuencia_por_dias_de_compra_y_ordena_por_atraso(cliente, url_admin_bd):
    e = empresa(url_admin_bd, edicion='micro')
    t = token(cliente, e['admin'])
    ids = caja_negocio.negocio(cliente, t)
    c = {}
    for nombre, telefono in (('Jorge', '51987654321'), ('Pedro', None), ('Luis', '51911222333'), ('Ana', '51900000001'), ('Rosa', None), ('Beto', None)):
        c[nombre] = cliente.post('/api/caja-negocio/clientes', headers=cabecera(t), json={'nombre': nombre, 'telefono': telefono}).json()['id']
    # Jorge: dos ventas el mismo día cuentan como una visita; cada 14 días y hace 24: le toca
    for fecha in ('2026-11-20', '2026-12-04', '2026-12-04'):
        caja_negocio.anotar(cliente, t, ids['corte'], fecha, cliente_id=c['Jorge'])
    # Pedro: cada 10 días y hace 8; la venta posterior a la fecha consultada no cuenta
    for fecha in ('2026-12-10', '2026-12-20', '2026-12-29'):
        caja_negocio.anotar(cliente, t, ids['corte'], fecha, cliente_id=c['Pedro'])
    # Luis: 21 días en dos intervalos, 10.5 se redondea a 11; hace 6
    for fecha in ('2026-12-01', '2026-12-08', '2026-12-22'):
        caja_negocio.anotar(cliente, t, ids['corte'], fecha, cliente_id=c['Luis'], colaborador_id=ids['mario'])
    # Ana: una sola visita; Rosa: la segunda venta se anuló; Beto: desactivado
    caja_negocio.anotar(cliente, t, ids['corte'], '2026-12-01', cliente_id=c['Ana'])
    caja_negocio.anotar(cliente, t, ids['corte'], '2026-12-01', cliente_id=c['Rosa'])
    anulada = caja_negocio.anotar(cliente, t, ids['corte'], '2026-12-11', cliente_id=c['Rosa'])
    assert cliente.post(f"/api/caja-negocio/movimientos/{anulada['id']}/anulacion", headers=cabecera(t), json={'motivo': 'Era otro cliente'}).status_code == 200
    for fecha in ('2026-11-01', '2026-11-15'):
        caja_negocio.anotar(cliente, t, ids['corte'], fecha, cliente_id=c['Beto'])
    cliente.put(f"/api/caja-negocio/clientes/{c['Beto']}", headers=cabecera(t), json={'nombre': 'Beto', 'activo': False})
    otra = empresa(url_admin_bd, edicion='micro')
    t2 = token(cliente, otra['admin'])
    ajenos = caja_negocio.negocio(cliente, t2)
    x = cliente.post('/api/caja-negocio/clientes', headers=cabecera(t2), json={'nombre': 'Jorge'}).json()['id']
    for fecha in ('2026-12-01', '2026-12-02'):
        caja_negocio.anotar(cliente, t2, ajenos['corte'], fecha, cliente_id=x)
    r = cliente.get(URL, headers=cabecera(t), params={'fecha': '2026-12-28'})
    assert r.status_code == 200
    assert r.json() == {'fecha': '2026-12-28', 'les_toca': 1, 'clientes': [
        {'cliente_id': c['Jorge'], 'nombre': 'Jorge', 'telefono': '51987654321', 'visitas': 2, 'ultima_visita': '2026-12-04', 'cada_dias': 14,
         'dias_desde': 24, 'le_toca': True,
         'mensaje': 'Hola Jorge, ya van 24 días desde tu última visita. ¿Te separo un turno esta semana? Responde con el día y la hora. Barbería de prueba'},
        {'cliente_id': c['Pedro'], 'nombre': 'Pedro', 'telefono': None, 'visitas': 2, 'ultima_visita': '2026-12-20', 'cada_dias': 10, 'dias_desde': 8,
         'le_toca': False,
         'mensaje': 'Hola Pedro, ya van 8 días desde tu última visita. ¿Te separo un turno esta semana? Responde con el día y la hora. Barbería de prueba'},
        {'cliente_id': c['Luis'], 'nombre': 'Luis', 'telefono': '51911222333', 'visitas': 3, 'ultima_visita': '2026-12-22', 'cada_dias': 11,
         'dias_desde': 6, 'le_toca': False,
         'mensaje': 'Hola Luis, ya van 6 días desde tu última visita. ¿Te separo un turno esta semana? Responde con el día y la hora. Barbería de prueba'}]}
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM cjn_movimiento WHERE empresa_id = %s AND cliente_id IS NOT NULL', (e['id'],)) == [(14,)]


def test_en_un_negocio_de_mercaderia_el_mensaje_no_ofrece_turno_y_sin_clientes_la_lista_esta_vacia(cliente, url_admin_bd):
    e = empresa(url_admin_bd, edicion='micro')
    t = token(cliente, e['admin'])
    ids = caja_negocio.negocio(cliente, t, giro='mercaderia')
    assert cliente.get(URL, headers=cabecera(t), params={'fecha': '2026-12-28'}).json() == {'fecha': '2026-12-28', 'les_toca': 0, 'clientes': []}
    k = cliente.post('/api/caja-negocio/clientes', headers=cabecera(t), json={'nombre': 'Doña Carmen'}).json()['id']
    for fecha in ('2026-12-20', '2026-12-21'):
        caja_negocio.anotar(cliente, t, ids['corte'], fecha, cliente_id=k)
    r = cliente.get(URL, headers=cabecera(t), params={'fecha': '2026-12-22'})
    assert r.json()['clientes'][0]['mensaje'] == 'Hola Doña Carmen, hace 1 día que no te vemos. Te esperamos esta semana en Barbería de prueba.'
    assert (r.json()['les_toca'], r.json()['clientes'][0]['le_toca']) == (1, True)


def test_sin_configuracion_409_fecha_invalida_422_sin_modulo_403_y_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd, edicion='micro')
    t = token(cliente, e['admin'])
    r = cliente.get(URL, headers=cabecera(t), params={'fecha': '2026-12-28'})
    assert (r.status_code, r.json()) == (409, {'codigo': 'CONFIGURACION', 'mensaje': 'configure primero el nombre y el giro del negocio'})
    assert cliente.get(URL, headers=cabecera(t)).status_code == 422
    assert cliente.get(URL, headers=cabecera(t), params={'fecha': "2026-12-28' OR 1=1"}).status_code == 422
    r = cliente.get(URL, headers=cabecera(t), params={'fecha': '2099-01-01'})
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'la fecha no puede ser posterior a hoy'})
    r = cliente.get(URL, headers=cabecera(t), params={'fecha': '2026-02-30'})
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'fecha inválida: 2026-02-30'})
    r = cliente.get(URL, headers=cabecera(token(cliente, empresa(url_admin_bd)['admin'])), params={'fecha': '2026-12-28'})
    assert (r.status_code, r.json()['codigo']) == (403, 'MODULO')
    assert cliente.get(URL, params={'fecha': '2026-12-28'}).status_code == 401
