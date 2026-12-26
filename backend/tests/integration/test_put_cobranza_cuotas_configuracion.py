"""PUT /api/cobranza-cuotas/configuracion: nombre de la organización y cómo llama a sus asociados y grupos (D-260)."""
from tests.integration.utils.datos import (
    cabecera,
    ejecutar,
    empresa,
    token,
    usuario_con_rol,
)

URL = '/api/cobranza-cuotas/configuracion'


def test_crea_y_cambia(cliente, url_admin_bd):
    e = empresa(url_admin_bd, edicion='micro')
    t = token(cliente, e['admin'])
    r = cliente.put(URL, headers=cabecera(t), json={'nombre': ' Junta del mercado ', 'asociado': 'puesto', 'grupo': 'pabellon'})
    assert (r.status_code, r.json()) == (200, {'nombre': 'Junta del mercado', 'asociado': 'puesto', 'grupo': 'pabellon'})
    r = cliente.put(URL, headers=cabecera(t), json={'nombre': 'Taxi Seguro', 'asociado': 'chofer', 'grupo': 'paradero'})
    assert (r.status_code, r.json()) == (200, {'nombre': 'Taxi Seguro', 'asociado': 'chofer', 'grupo': 'paradero'})
    assert ejecutar(url_admin_bd, 'SELECT nombre, asociado, grupo FROM cbc_config WHERE empresa_id = %s', (e['id'],)) == [('Taxi Seguro', 'chofer', 'paradero')]


def test_datos_invalidos_sin_permiso_sin_modulo_y_sin_token(cliente, url_admin_bd):
    e = empresa(url_admin_bd, edicion='micro')
    t = token(cliente, e['admin'])
    base = {'nombre': 'Junta', 'asociado': 'puesto', 'grupo': 'pabellon'}
    for cambio in ({'nombre': 'J'}, {'nombre': 'x' * 81}, {'asociado': 'cliente'}, {'grupo': 'piso'}, {'extra': 1}):
        assert cliente.put(URL, headers=cabecera(t), json={**base, **cambio}).status_code == 422, cambio
    r = cliente.put(URL, headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'contador'))), json=base)
    assert (r.status_code, r.json()['codigo']) == (403, 'NX011')
    r = cliente.put(URL, headers=cabecera(token(cliente, empresa(url_admin_bd)['admin'])), json=base)
    assert (r.status_code, r.json()['codigo']) == (403, 'MODULO')
    assert cliente.put(URL, json=base).status_code == 401
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM cbc_config WHERE empresa_id = %s', (e['id'],)) == [(0,)]
