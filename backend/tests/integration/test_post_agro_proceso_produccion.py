import uuid

from tests.integration.utils import agro
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol


def test_parte_con_cajas_por_calibre_y_categoria_y_descarte(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    m = agro.en_planta(url_admin_bd, cliente, e, t)
    p = agro.proceso(cliente, t, m)
    r = cliente.post(f"/api/agro/procesos/{p['id']}/produccion", json={'fecha': '2026-12-05', 'cajas': [{'presentacion': 'cj-25', 'calibre': 'g', 'categoria': 'extra', 'cajas': 30}],
                     'descarte': [{'destino': 'nacional', 'kilos': '60'}]}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (201, agro.proceso_esperado(p, m, kilos_cajas='750.000', kilos_descarte='60.000',
        cajas=[{'presentacion': 'CJ-25', 'calibre': 'G', 'categoria': 'EXTRA', 'cajas': 30, 'kilos': '750.000'}], descarte=[{'destino': 'nacional', 'kilos': '60.000'}]))
    assert ejecutar(url_admin_bd, 'SELECT presentacion, cajas, kilos::text FROM agr_proceso_caja WHERE empresa_id = %s', (e['id'],)) == [('CJ-25', 30, '750.000')]
    r = cliente.post(f"/api/agro/procesos/{p['id']}/produccion", json={'fecha': '2026-12-05', 'cajas': [{'presentacion': 'CJ-10', 'cajas': 20}]}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'en el proceso quedan 190.000 kg sin salir y el parte saca 200.000'})


def test_presentacion_calibre_o_categoria_fuera_de_la_ficha_responde_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    m = agro.en_planta(url_admin_bd, cliente, e, t)
    p = agro.proceso(cliente, t, m)
    url = f"/api/agro/procesos/{p['id']}/produccion"
    for caja, mensaje in (({'presentacion': 'CJ-50', 'cajas': 1}, 'presentación inexistente: CJ-50'), ({'presentacion': 'CJ-25', 'calibre': 'XL', 'cajas': 1}, 'el calibre XL no está en la ficha de PAP-SEC'),
                          ({'presentacion': 'CJ-25', 'categoria': 'TERCERA', 'cajas': 1}, 'la categoría TERCERA no está en la ficha de PAP-SEC')):
        r = cliente.post(url, json={'fecha': '2026-12-05', 'cajas': [caja]}, headers=cabecera(t))
        assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': mensaje})
    for cuerpo in ({'fecha': '2026-12-05'}, {'fecha': '2026-12-05', 'cajas': [{'presentacion': 'CJ-25', 'cajas': 0}]}, {'fecha': '2026-12-05', 'descarte': [{'destino': 'otro', 'kilos': '1'}]},
                   {'fecha': '2026-12-05', 'descarte': [{'destino': 'desecho', 'kilos': '-1'}]}, {'fecha': '2026-12-05', 'cajas': [{'presentacion': 'CJ-25', 'cajas': 1, 'x': 1}]}):
        assert (cliente.post(url, json=cuerpo, headers=cabecera(t)).status_code, cuerpo) == (422, cuerpo)
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM agr_proceso_caja WHERE empresa_id = %s', (e['id'],)) == [(0,)]


def test_orden_cerrada_409_otra_empresa_404_consulta_403_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    m = agro.en_planta(url_admin_bd, cliente, e, t)
    p = agro.producido(cliente, t, agro.proceso(cliente, t, m))
    cliente.post(f"/api/agro/procesos/{p['id']}/cierre", json={'fecha': '2026-12-06', 'almacen': 'PRINCIPAL', 'descarte_item_id': m['descarte'], 'valor_kilo_nacional': '4.5'},
                 headers=cabecera(t))
    url = f"/api/agro/procesos/{p['id']}/produccion"
    cuerpo = {'fecha': '2026-12-07', 'descarte': [{'destino': 'desecho', 'kilos': '1'}]}
    r = cliente.post(url, json=cuerpo, headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'ESTADO', 'mensaje': 'la orden de proceso OPA-1 está cerrada'})
    otra = empresa(url_admin_bd)
    agro.activar(url_admin_bd, otra)
    for i in (p['id'], str(uuid.uuid4())):
        r = cliente.post(f'/api/agro/procesos/{i}/produccion', json=cuerpo, headers=cabecera(token(cliente, otra['admin'])))
        assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'orden de proceso inexistente'})
    assert cliente.post(url, json=cuerpo, headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta')))).status_code == 403
    assert cliente.post(url, json=cuerpo).status_code == 401
