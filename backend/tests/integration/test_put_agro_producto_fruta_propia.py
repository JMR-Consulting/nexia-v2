import uuid

from tests.integration.utils import agro
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol

ITEM = """WITH r AS (INSERT INTO rubro (empresa_id, codigo, nombre, afecta_almacen, metodo_valuacion) VALUES (%s, %s, 'Rubro', %s, 'promedio')
                     ON CONFLICT (empresa_id, codigo) DO UPDATE SET nombre = EXCLUDED.nombre RETURNING id)
          INSERT INTO item (empresa_id, codigo, descripcion, tipo, unidad_base, rubro_id) SELECT %s, %s, 'Fruta propia', 'agricola', %s, id FROM r RETURNING id::text"""


def test_registra_y_cambia_el_item_de_la_fruta_propia(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = agro.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    a = ejecutar(url_admin_bd, ITEM, (e['id'], 'PROPIA', True, e['id'], 'PAP-PRO', 'KGM'))[0][0]
    b = ejecutar(url_admin_bd, ITEM, (e['id'], 'PROPIA', True, e['id'], 'PAP-PR2', 'KGM'))[0][0]
    r = cliente.put(f"/api/agro/productos/{m['paprika']}/fruta-propia", json={'item_propio_id': a}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (200, {'item_id': m['paprika'], 'producto': 'PAP-SEC', 'item_propio_id': a, 'item_propio': 'PAP-PRO', 'descripcion_propio': 'Fruta propia'})
    r = cliente.put(f"/api/agro/productos/{m['paprika']}/fruta-propia", json={'item_propio_id': b}, headers=cabecera(t))
    assert (r.status_code, r.json()['item_propio']) == (200, 'PAP-PR2')
    assert ejecutar(url_admin_bd, 'SELECT item_propio_id::text FROM agr_producto_propio WHERE empresa_id = %s', (e['id'],)) == [(b,)]


def test_no_se_cambia_despues_de_una_cosecha(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    m = agro.campo(url_admin_bd, cliente, e, t)
    cliente.post(f"/api/agro/campanas/{m['campana']}/cosechas", json={'fecha': '2026-12-03', 'recepcion_id': m['cosecha']['id'], 'almacen': 'PRINCIPAL', 'valor_kilo': '9.5'},
                 headers=cabecera(t))
    otro = ejecutar(url_admin_bd, ITEM, (e['id'], 'AGRO', True, e['id'], 'PAP-PR2', 'KGM'))[0][0]
    r = cliente.put(f"/api/agro/productos/{m['paprika']}/fruta-propia", json={'item_propio_id': otro}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'EN_USO', 'mensaje': 'ya entraron cosechas con el ítem PAP-PRO: no se cambia'})
    assert ejecutar(url_admin_bd, 'SELECT item_propio_id::text FROM agr_producto_propio WHERE empresa_id = %s', (e['id'],)) == [(m['propia'],)]


def test_item_invalido_para_fruta_propia(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = agro.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    url = f"/api/agro/productos/{m['paprika']}/fruta-propia"
    casos = [(m['paprika'], 'la fruta propia va en un ítem distinto del producto: así no se promedia con la comprada'),
             (ejecutar(url_admin_bd, ITEM, (e['id'], 'NOALM', False, e['id'], 'X-NOALM', 'KGM'))[0][0], 'el ítem X-NOALM no está en un rubro que afecte al almacén'),
             (ejecutar(url_admin_bd, ITEM, (e['id'], 'PROPIA', True, e['id'], 'X-NIU', 'NIU'))[0][0], 'el ítem X-NIU debe tener la misma unidad que PAP-SEC')]
    for item, mensaje in casos:
        r = cliente.put(url, json={'item_propio_id': item}, headers=cabecera(t))
        assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': mensaje})
    ejecutar(url_admin_bd, "UPDATE rubro SET afecta_almacen = true WHERE empresa_id = %s AND codigo = 'AGRO' RETURNING id", (e['id'],))
    cliente.put(f"/api/agro/productos/{m['ajo']}/fruta-propia", json={'item_propio_id': ejecutar(url_admin_bd, ITEM, (e['id'], 'PROPIA', True, e['id'], 'AJO-PRO', 'KGM'))[0][0]},
                headers=cabecera(t))
    ajo_propio = ejecutar(url_admin_bd, "SELECT id::text FROM item WHERE empresa_id = %s AND codigo = 'AJO-PRO'", (e['id'],))[0][0]
    r = cliente.put(url, json={'item_propio_id': ajo_propio}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'EXISTE', 'mensaje': 'el ítem AJO-PRO ya es la fruta propia de AJO-NAP'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM agr_producto_propio WHERE empresa_id = %s AND item_id = %s', (e['id'], m['paprika'])) == [(0,)]


def test_producto_inexistente_o_que_no_es_agricola_y_cuerpo_invalido(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = agro.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    r = cliente.put(f"/api/agro/productos/{uuid.uuid4()}/fruta-propia", json={'item_propio_id': m['ajo']}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'producto inexistente'})
    r = cliente.put(f"/api/agro/productos/{m['paprika']}/fruta-propia", json={'item_propio_id': str(uuid.uuid4())}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'ítem inexistente'})
    r = cliente.put(f"/api/agro/productos/{m['paprika']}/fruta-propia", json={'item_propio_id': m['ajo'], 'extra': 1}, headers=cabecera(t))
    assert (r.status_code, r.json()['detalle']) == (422, [{'campo': 'extra', 'error': 'Extra inputs are not permitted'}])
    r = cliente.put(f"/api/agro/productos/{m['paprika']}/fruta-propia", json={'item_propio_id': 'PAP-PRO'}, headers=cabecera(t))
    assert (r.status_code, r.json()['detalle'][0]['campo']) == (422, 'item_propio_id')


def test_sin_permiso_otra_empresa_y_sin_token(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = agro.preparar(url_admin_bd, e)
    a = ejecutar(url_admin_bd, ITEM, (e['id'], 'PROPIA', True, e['id'], 'PAP-PRO', 'KGM'))[0][0]
    url = f"/api/agro/productos/{m['paprika']}/fruta-propia"
    r = cliente.put(url, json={'item_propio_id': a}, headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))))
    assert (r.status_code, r.json()) == (403, {'codigo': 'NX011', 'mensaje': 'se requiere el permiso agro.maestro.administrar (367)'})
    otra = empresa(url_admin_bd)
    agro.activar(url_admin_bd, otra)
    r = cliente.put(url, json={'item_propio_id': a}, headers=cabecera(token(cliente, otra['admin'])))
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'producto inexistente'})
    r = cliente.put(url, json={'item_propio_id': a})
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM agr_producto_propio WHERE empresa_id = %s', (e['id'],)) == [(0,)]
