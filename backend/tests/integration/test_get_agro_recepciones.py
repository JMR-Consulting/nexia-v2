from tests.integration.utils import agro
from tests.integration.utils.datos import cabecera, empresa, token, usuario_con_rol

URL = '/api/agro/recepciones'


def test_lista_por_periodo_y_estado_solo_de_la_empresa(cliente, url_admin_bd):
    e, otra = empresa(url_admin_bd), empresa(url_admin_bd)
    m = agro.preparar(url_admin_bd, e)
    m2 = agro.preparar(url_admin_bd, otra)
    t = token(cliente, e['admin'])
    agro.ficha(cliente, t, m)
    a = agro.recepcion(cliente, t, m)
    b = agro.recepcion(cliente, t, m, guia='EG01-126', fecha='2026-12-03')
    agro.recepcion(cliente, t, m, guia='EG01-127', fecha='2026-11-30')
    agro.recepcion(cliente, token(cliente, otra['admin']), m2)
    cliente.put(f"/api/agro/recepciones/{b['id']}/calidad", json={'fecha': '2026-12-03', 'muestra': '5', 'dictamen': 'rechazado', 'observacion': 'Humedad alta'},
                headers=cabecera(t))
    c = token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))
    r = cliente.get(URL, params={'desde': '2026-12-01', 'hasta': '2026-12-31'}, headers=cabecera(c))
    assert (r.status_code, [(x['registro'], x['guia'], x['estado']) for x in r.json()]) == (200, [('TBR-1', 'EG01-125', 'por_evaluar'), ('TBR-2', 'EG01-126', 'rechazado')])
    assert r.json()[0] == a
    r = cliente.get(URL, params={'desde': '2026-11-01', 'hasta': '2026-12-31', 'estado': 'por_evaluar'}, headers=cabecera(c))
    assert (r.status_code, [x['registro'] for x in r.json()]) == (200, ['TBR-3', 'TBR-1'])


def test_periodo_invalido_422_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    agro.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    r = cliente.get(URL, params={'desde': '2026-12-31', 'hasta': '2026-12-01'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'el periodo va de una fecha a otra igual o posterior, de hasta un año'})
    assert cliente.get(URL, params={'desde': '2026-12-01', 'hasta': '2026-12-31', 'estado': 'otro'}, headers=cabecera(t)).status_code == 422
    assert cliente.get(URL, params={'desde': '2026-12-01', 'hasta': '2026-12-31'}).status_code == 401
