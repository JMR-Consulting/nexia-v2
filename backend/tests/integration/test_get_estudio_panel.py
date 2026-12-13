from tests.integration.utils import estudio
from tests.integration.utils.datos import cabecera, empresa, token, usuario_con_rol


def _fila(c, obligacion, vence, estado, presentada=None, orden=None, responsable=None):
    return {'cliente_id': c['id'], 'ruc': c['ruc'], 'cliente': c['nombre'], 'responsable': responsable, 'obligacion': obligacion, 'periodo': '2026-10',
            'vence': vence, 'presentada': presentada, 'numero_orden': orden, 'estado': estado}


def test_estado_de_cada_declaracion_del_periodo_contra_el_cronograma_y_honorarios(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    a = estudio.cliente(cliente, t, estudio.RUC[0], 'Alfa S.A.C.', honorario='800.00', responsable=e['admin'])
    b = estudio.cliente(cliente, t, estudio.RUC[1], 'Beta S.A.C.', regimen='mype', obligaciones=['igv_renta'], honorario='500.00')
    g = estudio.cliente(cliente, t, estudio.RUC[8], 'Gamma S.A.C.', buen_contribuyente=True, obligaciones=['igv_renta', 'plame'])
    d = estudio.cliente(cliente, t, estudio.RUC[3], 'Delta S.A.C.', honorario='300.00')
    cliente.put(f"/api/estudio/clientes/{d['id']}", headers=cabecera(t), json={'regimen': 'general', 'obligaciones': ['plame'], 'activo': False})
    estudio.declarar(cliente, t, a['id'], 'igv_renta', '2026-10', '2026-11-14', '750000001')
    estudio.declarar(cliente, t, g['id'], 'plame', '2026-10', '2026-11-25', '750000002')
    r = cliente.get('/api/estudio/panel', params={'periodo': '2026-10', 'al': '2026-11-17'}, headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))))
    # al 17/11: el 0 venció el 16 (PLAME vencida); el 1 vence hoy (por vencer); buenos contribuyentes vencen el 24 (5 días hábiles: pendiente);
    # el PLAME de Gamma se presentó el 25, después del 24 (fuera de plazo); Delta está inactivo
    assert (r.status_code, r.json()) == (200, {'periodo': '2026-10', 'al': '2026-11-17', 'clientes': 3, 'honorarios': '1300.00',
                                               'resumen': {'vencida': 1, 'por_vencer': 1, 'pendiente': 1, 'presentada_tarde': 1, 'presentada': 1, 'sin_cronograma': 0},
                                               'declaraciones': [
        _fila(a, 'igv_renta', '2026-11-16', 'presentada', '2026-11-14', '750000001', e['admin']), _fila(a, 'plame', '2026-11-16', 'vencida', responsable=e['admin']),
        _fila(b, 'igv_renta', '2026-11-17', 'por_vencer'),
        _fila(g, 'igv_renta', '2026-11-24', 'pendiente'), _fila(g, 'plame', '2026-11-24', 'presentada_tarde', '2026-11-25', '750000002')]})
    # el 11/11 faltan 3 días hábiles para el 16 (12, 13 y 16): por vencer; para el 17, 4: pendiente; el 10/11, para el 16, 4: pendiente
    estados = lambda al: [x['estado'] for x in cliente.get('/api/estudio/panel', params={'periodo': '2026-10', 'al': al}, headers=cabecera(t)).json()['declaraciones']]
    assert estados('2026-11-11') == ['presentada', 'por_vencer', 'pendiente', 'pendiente', 'presentada_tarde']
    assert estados('2026-11-10')[1] == 'pendiente'
    # un periodo sin cronograma publicado
    assert {x['estado'] for x in cliente.get('/api/estudio/panel', params={'periodo': '2027-03'}, headers=cabecera(t)).json()['declaraciones']} == {'sin_cronograma'}


def test_periodo_invalido_422_sin_modulo_403_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    for p in ({'periodo': '2026-13'}, {}, {'periodo': '2026-10', 'al': 'ayer'}):
        assert cliente.get('/api/estudio/panel', params=p, headers=cabecera(t)).status_code == 422, p
    c = empresa(url_admin_bd, edicion='confeccion')
    assert cliente.get('/api/estudio/panel', params={'periodo': '2026-10'}, headers=cabecera(token(cliente, c['admin']))).status_code == 403
    assert cliente.get('/api/estudio/panel', params={'periodo': '2026-10'}).status_code == 401
