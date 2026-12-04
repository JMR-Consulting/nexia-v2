import uuid

from tests.integration.utils import agro
from tests.integration.utils.datos import cabecera, empresa, token, usuario_con_rol


def test_orden_con_sus_lotes_cajas_y_descarte(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    m = agro.en_planta(url_admin_bd, cliente, e, t)
    p = agro.producido(cliente, t, agro.proceso(cliente, t, m))
    r = cliente.get(f"/api/agro/procesos/{p['id']}", headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))))
    assert (r.status_code, r.json()) == (200, agro.proceso_esperado(p, m, kilos_cajas='900.000', kilos_descarte='80.000', cajas=[
        {'presentacion': 'CJ-10', 'calibre': 'M', 'categoria': 'PRIMERA', 'cajas': 15, 'kilos': '150.000'},
        {'presentacion': 'CJ-25', 'calibre': 'G', 'categoria': 'EXTRA', 'cajas': 30, 'kilos': '750.000'}],
        descarte=[{'destino': 'desecho', 'kilos': '20.000'}, {'destino': 'nacional', 'kilos': '60.000'}]))


def test_otra_empresa_404_uuid_invalido_422_sin_modulo_403_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    m = agro.preparar(url_admin_bd, e)
    x = cliente.post('/api/agro/procesos', json={'fecha': '2026-12-04', 'item_id': m['paprika']}, headers=cabecera(t)).json()
    otra = empresa(url_admin_bd)
    agro.activar(url_admin_bd, otra)
    for i in (x['id'], str(uuid.uuid4())):
        r = cliente.get(f'/api/agro/procesos/{i}', headers=cabecera(token(cliente, otra['admin'])))
        assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'orden de proceso inexistente'})
    assert cliente.get('/api/agro/procesos/no-uuid', headers=cabecera(t)).status_code == 422
    sin = empresa(url_admin_bd)
    r = cliente.get(f"/api/agro/procesos/{x['id']}", headers=cabecera(token(cliente, sin['admin'])))
    assert (r.status_code, r.json()) == (403, {'codigo': 'MODULO', 'mensaje': 'la empresa no tiene contratado el módulo Agroexportación'})
    assert cliente.get(f"/api/agro/procesos/{x['id']}").status_code == 401
