from tests.integration.utils import agro
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol

URL = '/api/agro/fundos'


def test_lista_los_fundos_de_la_empresa_con_lotes_y_campanas(cliente, url_admin_bd):
    e, otra = empresa(url_admin_bd), empresa(url_admin_bd)
    m = agro.preparar(url_admin_bd, e)
    agro.preparar(url_admin_bd, otra)
    t = token(cliente, e['admin'])
    ids = agro.campana(cliente, t, m)
    agro.fundo(cliente, token(cliente, otra['admin']), 'F-OTRA', 'propio', None)
    r = cliente.get(URL, headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))))
    assert (r.status_code, r.json()) == (200, [{'id': ids['fundo'], 'codigo': 'F-01', 'nombre': 'Fundo F-01', 'tenencia': 'alquilado', 'tercero_documento': '20512345671',
                                               'tercero': 'Agrícola Valle Sur S.A.C.', 'ubicacion': 'Supe, Barranca', 'hectareas': '25.00',
                                               'lotes': [{'id': ids['lote'], 'codigo': 'L-01', 'item_id': m['paprika'], 'producto': 'PAP-SEC', 'variedad': 'Papri King',
                                                          'hectareas': '10.00', 'cultivo': 'anual', 'campanas': [{'id': ids['campana'], 'codigo': '2026', 'siembra': '2026-04-01',
                                                                                              'cosecha_desde': None, 'estado': 'abierta'}]}]}])


def test_sin_modulo_403_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.get(URL, headers=cabecera(token(cliente, e['admin'])))
    assert (r.status_code, r.json()) == (403, {'codigo': 'MODULO', 'mensaje': 'la empresa no tiene contratado el módulo Agroexportación'})
    assert cliente.get(URL).status_code == 401
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM agr_fundo WHERE empresa_id = %s', (e['id'],)) == [(0,)]
