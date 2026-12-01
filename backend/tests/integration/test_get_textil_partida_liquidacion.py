import uuid

from tests.integration.utils import textil
from tests.integration.utils.datos import cabecera, empresa, token


def test_devuelve_la_liquidacion_y_404_si_aun_no_se_liquida(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    p, t, m = textil.lista_para_liquidar(cliente, url_admin_bd, e)
    r = cliente.get(f"/api/textil/partidas/{p['id']}/liquidacion", headers=cabecera(t))
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'liquidación de la partida inexistente'})
    x = cliente.post(f"/api/textil/partidas/{p['id']}/liquidacion", json={'fecha': '2026-11-21', 'item_id': m['tela'], 'almacen': 'PRINCIPAL'}, headers=cabecera(t)).json()
    r = cliente.get(f"/api/textil/partidas/{p['id']}/liquidacion", headers=cabecera(t))
    assert (r.status_code, r.json(), x['metros'], x['metros_kilo']) == (200, x, None, None)


def test_otra_empresa_404_uuid_invalido_422_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    p, _ = textil.enviada(cliente, url_admin_bd, e)
    otra = empresa(url_admin_bd)
    textil.activar(url_admin_bd, otra)
    to = token(cliente, otra['admin'])
    for i in (p['id'], str(uuid.uuid4())):
        r = cliente.get(f'/api/textil/partidas/{i}/liquidacion', headers=cabecera(to))
        assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'partida inexistente'})
    assert cliente.get('/api/textil/partidas/x/liquidacion', headers=cabecera(to)).status_code == 422
    assert cliente.get(f"/api/textil/partidas/{p['id']}/liquidacion").status_code == 401
