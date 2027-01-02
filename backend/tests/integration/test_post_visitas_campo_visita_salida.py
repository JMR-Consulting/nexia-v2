"""POST /api/visitas-campo/visitas/{id}/salida: el visitador marca «Salí»; queda el tiempo en el lugar (D-270)."""
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token
from tests.integration.utils.visitas_campo import TALLER_A, jornada, llegada, lugar, visitador


def test_marca_la_salida_con_su_nota_y_no_dos_veces(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    a = lugar(cliente, token(cliente, e['admin']), TALLER_A)
    _, tv = visitador(cliente, url_admin_bd, e['id'])
    jornada(cliente, tv)
    v = llegada(cliente, tv, a, -12.046374, -77.042793)
    ejecutar(url_admin_bd, "UPDATE vsc_visita SET llegada = llegada - interval '47 minutes' WHERE id = %s RETURNING 1", (v['id'],))
    url = f"/api/visitas-campo/visitas/{v['id']}/salida"
    r = cliente.post(url, headers=cabecera(tv), json={'latitud': -12.046, 'longitud': -77.042793, 'precision_m': 6, 'nota': 'OP 4521: 12 prendas con costura abierta'})
    s = r.json()
    assert (r.status_code, s['minutos'], s['salida_distancia_m'], s['estado'], s['nota'], s['salida'] is not None) == (
        200, 47, 42, 'correcta', 'OP 4521: 12 prendas con costura abierta', True)
    assert ejecutar(url_admin_bd, 'SELECT salida_distancia_m, salida_precision_m, nota FROM vsc_visita WHERE id = %s', (v['id'],)) == [
        (42, 6, 'OP 4521: 12 prendas con costura abierta')]
    r = cliente.post(url, headers=cabecera(tv), json={'latitud': -12.046, 'longitud': -77.04, 'precision_m': 6})
    assert (r.status_code, r.json()) == (409, {'codigo': 'CERRADA', 'mensaje': 'ya marcó la salida de esta visita'})


def test_no_marca_la_salida_de_otro_visitador_ni_con_datos_invalidos(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    a = lugar(cliente, token(cliente, e['admin']), TALLER_A)
    _, tv = visitador(cliente, url_admin_bd, e['id'])
    _, otro = visitador(cliente, url_admin_bd, e['id'])
    jornada(cliente, tv)
    v = llegada(cliente, tv, a, -12.046374, -77.042793)
    url, punto = f"/api/visitas-campo/visitas/{v['id']}/salida", {'latitud': -12.046, 'longitud': -77.04, 'precision_m': 6}
    r = cliente.post(url, headers=cabecera(otro), json=punto)
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'visita inexistente'})
    for cuerpo in ({**punto, 'nota': ''}, {**punto, 'nota': 'x' * 301}, {'latitud': -12}, {**punto, 'salida': '10:00'}):
        assert cliente.post(url, headers=cabecera(tv), json=cuerpo).status_code == 422, cuerpo
    assert cliente.post('/api/visitas-campo/visitas/no-es-uuid/salida', headers=cabecera(tv), json=punto).status_code == 422
    assert cliente.post(url, json=punto).status_code == 401
    assert ejecutar(url_admin_bd, 'SELECT salida IS NULL FROM vsc_visita WHERE id = %s', (v['id'],)) == [(True,)]
