"""GET /api/visitas-campo/visitadores: usuarios de la empresa con permiso para marcar visitas (D-270)."""
from tests.integration.utils.datos import cabecera, empresa, token, usuario_con_rol
from tests.integration.utils.visitas_campo import visitador


def test_lista_solo_a_quienes_marcan_en_esta_empresa(cliente, url_admin_bd):
    e, otra = empresa(url_admin_bd), empresa(url_admin_bd)
    u1, _ = visitador(cliente, url_admin_bd, e['id'])
    visitador(cliente, url_admin_bd, otra['id'])
    usuario_con_rol(url_admin_bd, e['id'], 'consulta')
    r = cliente.get('/api/visitas-campo/visitadores', headers=cabecera(token(cliente, e['admin'])))
    assert (r.status_code, r.json()) == (200, [{'usuario_id': u1, 'nombre': 'visitador'}])
    _, tv = visitador(cliente, url_admin_bd, e['id'])
    r = cliente.get('/api/visitas-campo/visitadores', headers=cabecera(tv))
    assert (r.status_code, r.json()['codigo']) == (403, 'NX011')
    assert cliente.get('/api/visitas-campo/visitadores').status_code == 401
