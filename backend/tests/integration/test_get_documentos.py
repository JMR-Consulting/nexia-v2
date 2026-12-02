from tests.integration.utils import plataforma
from tests.integration.utils.datos import cabecera, empresa, token


def test_lista_los_documentos_de_la_empresa_del_mas_reciente_al_mas_antiguo(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    m = plataforma.movimiento(cliente, url_admin_bd, e, t)
    r = cliente.get('/api/documentos', headers=cabecera(t))
    doc = lambda x, tipo, fecha: {'id': x['id'], 'tipo': tipo, 'modulo': 'almacenes', 'serie': tipo, 'numero': 1, 'fecha': fecha, 'moneda': 'PEN', 'estado': 'confirmado',
                                  'tercero': None}
    assert (r.status_code, r.json()) == (200, [doc(m['vale'], 'VS', '2026-11-10'), doc(m['inicial'], 'SII', '2026-11-01')])
    assert cliente.get('/api/documentos', params={'limite': 1}, headers=cabecera(t)).json() == [doc(m['vale'], 'VS', '2026-11-10')]
    otra = empresa(url_admin_bd)
    assert cliente.get('/api/documentos', headers=cabecera(token(cliente, otra['admin']))).json() == []


def test_limite_invalido_422_y_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    for limite in (0, 501, 'diez', "1; DROP TABLE documento"):
        assert (cliente.get('/api/documentos', params={'limite': limite}, headers=cabecera(t)).status_code, limite) == (422, limite)
    assert cliente.get('/api/documentos').status_code == 401
    assert cliente.get('/api/documentos', headers=cabecera('token-falso')).status_code == 401
