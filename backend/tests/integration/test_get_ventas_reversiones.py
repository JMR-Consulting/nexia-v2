from tests.integration.utils.cpe import configurar_emisor
from tests.integration.utils.datos import cabecera, empresa, token
from tests.integration.utils.percepciones import retencion_aceptada

URL = '/api/ventas/reversiones'


def test_lista_los_resumenes_de_la_empresa(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    configurar_emisor(cliente, t)
    assert cliente.get(URL, headers=cabecera(t)).json() == []
    rt = retencion_aceptada(cliente, t, url_admin_bd, e)
    b = cliente.post(URL, headers=cabecera(t), json={'comprobantes': [{'tipo': '20', 'comprobante_id': rt['id'], 'motivo': 'Error'}]}).json()
    r = cliente.get(URL, headers=cabecera(t))
    assert (r.status_code, r.json()) == (200, [b])
    assert cliente.get(URL, headers=cabecera(token(cliente, empresa(url_admin_bd)['admin']))).json() == []


def test_sin_token_401(cliente, url_admin_bd):
    r = cliente.get(URL)
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
