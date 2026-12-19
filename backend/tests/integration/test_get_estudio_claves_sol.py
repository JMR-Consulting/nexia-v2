from tests.integration.utils import estudio
from tests.integration.utils.datos import cabecera, empresa, token, usuario_con_rol


def test_dice_que_clientes_activos_tienen_clave_sin_devolverla(cliente, url_admin_bd):
    e = empresa(url_admin_bd, es_estudio=True)
    t = token(cliente, e['admin'])
    a = estudio.cliente(cliente, t, estudio.RUC[0], 'Alfa S.A.C.')
    b = estudio.cliente(cliente, t, estudio.RUC[1], 'Beta S.A.C.')
    d = estudio.cliente(cliente, t, estudio.RUC[3], 'Delta S.A.C.')
    k = cliente.put(f"/api/estudio/clientes/{a['id']}/clave-sol", headers=cabecera(t), json={'usuario_sol': 'ALFA2026', 'clave_sol': 'claveSOL-1'}).json()
    cliente.put(f"/api/estudio/clientes/{d['id']}", headers=cabecera(t), json={'regimen': 'general', 'obligaciones': ['plame'], 'activo': False})
    r = cliente.get('/api/estudio/claves-sol', headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))))
    assert (r.status_code, r.json()) == (200, [k, {'cliente_id': b['id'], 'ruc': b['ruc'], 'cliente': 'Beta S.A.C.', 'configurada': False, 'usuario_sol': None,
                                                   'actualizado_en': None}])
    assert 'claveSOL' not in r.text


def test_sin_modulo_403_sin_token_401(cliente, url_admin_bd):
    c = empresa(url_admin_bd, edicion='confeccion')
    assert cliente.get('/api/estudio/claves-sol', headers=cabecera(token(cliente, c['admin']))).status_code == 403
    assert cliente.get('/api/estudio/claves-sol').status_code == 401
