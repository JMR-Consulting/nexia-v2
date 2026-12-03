from tests.integration.utils import agro
from tests.integration.utils.datos import cabecera, empresa, token, usuario_con_rol

URL = '/api/agro/liquidaciones'


def test_lista_por_periodo_solo_de_la_empresa(cliente, url_admin_bd):
    e, otra = empresa(url_admin_bd), empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    m = agro.preparar_liquidacion(url_admin_bd, cliente, e, t)
    agro.preparar(url_admin_bd, otra)
    a = agro.aceptada(cliente, t, m)
    b = agro.aceptada(cliente, t, m, guia='EG01-126')
    base = {'productor_documento': '41234567', 'comprobante': '04', 'serie': 'E001', 'afectacion': 'exonerado'}
    x = cliente.post(URL, json={**base, 'fecha': '2026-12-03', 'numero': '1', 'recepciones': [a['id']]}, headers=cabecera(t)).json()
    cliente.post(URL, json={**base, 'fecha': '2027-01-05', 'numero': '2', 'recepciones': [b['id']]}, headers=cabecera(t))
    c = token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))
    r = cliente.get(URL, params={'desde': '2026-12-01', 'hasta': '2026-12-31'}, headers=cabecera(c))
    assert (r.status_code, r.json()) == (200, [{k: v for k, v in x.items() if k not in ('lineas', 'asiento_id')}])
    r = cliente.get(URL, params={'desde': '2026-12-01', 'hasta': '2026-12-31'}, headers=cabecera(token(cliente, otra['admin'])))
    assert (r.status_code, r.json()) == (200, [])


def test_periodo_invalido_422_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    agro.preparar(url_admin_bd, e)
    r = cliente.get(URL, params={'desde': '2026-12-31', 'hasta': '2026-12-01'}, headers=cabecera(token(cliente, e['admin'])))
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'el periodo va de una fecha a otra igual o posterior, de hasta un año'})
    assert cliente.get(URL, params={'desde': '2026-12-01', 'hasta': '2026-12-31'}).status_code == 401
