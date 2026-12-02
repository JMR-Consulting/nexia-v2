from tests.integration.utils import plataforma
from tests.integration.utils.datos import cabecera, empresa, token


def test_lista_la_bitacora_de_auditoria_de_la_empresa_de_lo_mas_reciente(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    m = plataforma.movimiento(cliente, url_admin_bd, e, t)
    r = cliente.get('/api/auditoria', params={'limite': 2}, headers=cabecera(t))
    y = r.json()
    assert (r.status_code, y) == (200, [
        {'registrado_en': y[0]['registrado_en'], 'origen': 'usuario', 'usuario': 'Administrador', 'tabla': 'asiento', 'operacion': 'UPDATE', 'registro_id': m['vale']['asiento_id']},
        {'registrado_en': y[1]['registrado_en'], 'origen': 'usuario', 'usuario': 'Administrador', 'tabla': 'documento_transicion', 'operacion': 'INSERT',
         'registro_id': y[1]['registro_id']}])
    assert y[0]['registrado_en'] >= y[1]['registrado_en']
    assert len(cliente.get('/api/auditoria', headers=cabecera(t)).json()) > 2
    assert all(x['tabla'] != 'asiento' or x['registro_id'] != m['vale']['asiento_id']
               for x in cliente.get('/api/auditoria', headers=cabecera(token(cliente, empresa(url_admin_bd)['admin']))).json())


def test_limite_invalido_422_y_sin_token_401(cliente, url_admin_bd):
    t = token(cliente, empresa(url_admin_bd)['admin'])
    for limite in (0, 501, 'todo'):
        assert (cliente.get('/api/auditoria', params={'limite': limite}, headers=cabecera(t)).status_code, limite) == (422, limite)
    assert cliente.get('/api/auditoria').status_code == 401
