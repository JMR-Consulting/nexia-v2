import uuid

from tests.integration.utils import textil
from tests.integration.utils.datos import cabecera, empresa, token


def test_detalle_con_lotes_y_movimientos(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = textil.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    p = textil.partida(cliente, t, [{'lote_id': textil.ingreso(cliente, t, m)['id'], 'kilos': '600'}])
    r = cliente.get(f"/api/textil/partidas/{p['id']}", headers=cabecera(t))
    assert (r.status_code, r.json()) == (200, p)


def test_otra_empresa_404_uuid_invalido_422_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = textil.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    p = textil.partida(cliente, t, [{'lote_id': textil.ingreso(cliente, t, m)['id'], 'kilos': '600'}])
    otra = empresa(url_admin_bd)
    textil.activar(url_admin_bd, otra)
    to = token(cliente, otra['admin'])
    for i in (p['id'], str(uuid.uuid4())):
        r = cliente.get(f'/api/textil/partidas/{i}', headers=cabecera(to))
        assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'partida inexistente'})
    assert cliente.get('/api/textil/partidas/PTX-1', headers=cabecera(to)).status_code == 422
    assert cliente.get(f"/api/textil/partidas/{p['id']}").status_code == 401
