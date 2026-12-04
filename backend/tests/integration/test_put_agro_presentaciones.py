import uuid

from tests.integration.utils import agro
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol


def test_carga_cambia_y_no_quita_presentaciones_producidas(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    m = agro.en_planta(url_admin_bd, cliente, e, t)
    r = cliente.get('/api/agro/presentaciones', headers=cabecera(t))
    assert (r.status_code, r.json()) == (200, [{'codigo': 'CJ-10', 'nombre': 'Caja de 10 kg', 'item_id': m['caja10'], 'producto': 'PAP-CJ10', 'kilos_caja': '10.000'},
                                               {'codigo': 'CJ-25', 'nombre': 'Caja de 25 kg', 'item_id': m['caja25'], 'producto': 'PAP-CJ25', 'kilos_caja': '25.000'}])
    r = cliente.put('/api/agro/presentaciones', json={'presentaciones': [{'codigo': 'cj-25', 'nombre': "Caja 25 <b>kg</b>'--", 'item_id': m['caja25'], 'kilos_caja': '24.5'}]},
                    headers=cabecera(t))
    assert (r.status_code, r.json()) == (200, [{'codigo': 'CJ-25', 'nombre': "Caja 25 <b>kg</b>'--", 'item_id': m['caja25'], 'producto': 'PAP-CJ25', 'kilos_caja': '24.500'}])
    assert ejecutar(url_admin_bd, 'SELECT codigo, kilos_caja::text FROM agr_presentacion WHERE empresa_id = %s', (e['id'],)) == [('CJ-25', '24.500')]
    p = agro.proceso(cliente, t, m)
    cliente.post(f"/api/agro/procesos/{p['id']}/produccion", json={'fecha': '2026-12-05', 'cajas': [{'presentacion': 'CJ-25', 'cajas': 2}]}, headers=cabecera(t))
    r = cliente.put('/api/agro/presentaciones', json={'presentaciones': []}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'EN_USO', 'mensaje': 'no se puede quitar CJ-25: ya tiene cajas producidas'})


def test_item_inexistente_404_servicio_422_datos_invalidos_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    agro.preparar(url_admin_bd, e)
    falso = str(uuid.uuid4())
    r = cliente.put('/api/agro/presentaciones', json={'presentaciones': [{'codigo': 'CJ-25', 'nombre': 'Caja', 'item_id': falso, 'kilos_caja': '25'}]}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': f'ítem inexistente: {falso}'})
    srv = agro.producto(url_admin_bd, e, 'SRV-FLETE', 'Flete', tipo='servicio')
    r = cliente.put('/api/agro/presentaciones', json={'presentaciones': [{'codigo': 'CJ-25', 'nombre': 'Caja', 'item_id': srv, 'kilos_caja': '25'}]}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'el ítem SRV-FLETE es un servicio: la caja es un producto'})
    base = {'codigo': 'CJ-25', 'nombre': 'Caja', 'item_id': srv, 'kilos_caja': '25'}
    for x in ({**base, 'kilos_caja': '0'}, {**base, 'codigo': "C'J"}, {**base, 'item_id': 'x'}, {**base, 'nombre': 'C'}, {**base, 'extra': 1}):
        assert (cliente.put('/api/agro/presentaciones', json={'presentaciones': [x]}, headers=cabecera(t)).status_code, x) == (422, x)
    assert cliente.put('/api/agro/presentaciones', json={'presentaciones': [base, {**base, 'codigo': 'cj-25'}]}, headers=cabecera(t)).status_code == 422
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM agr_presentacion WHERE empresa_id = %s', (e['id'],)) == [(0,)]


def test_contador_403_sin_modulo_403_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    agro.preparar(url_admin_bd, e)
    c = token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'contador'))
    assert cliente.put('/api/agro/presentaciones', json={'presentaciones': []}, headers=cabecera(c)).status_code == 403
    sin = empresa(url_admin_bd)
    r = cliente.put('/api/agro/presentaciones', json={'presentaciones': []}, headers=cabecera(token(cliente, sin['admin'])))
    assert (r.status_code, r.json()) == (403, {'codigo': 'MODULO', 'mensaje': 'la empresa no tiene contratado el módulo Agroexportación'})
    assert cliente.put('/api/agro/presentaciones', json={'presentaciones': []}).status_code == 401
