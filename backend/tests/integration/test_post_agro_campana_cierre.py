import uuid

from tests.integration.utils import agro
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol


def test_cierra_con_el_costo_real_de_costos_y_el_resultado_de_la_campana(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    m = agro.campo(url_admin_bd, cliente, e, t)
    c = cliente.get(f"/api/agro/campanas/{m['campana']}/costo", headers=cabecera(t)).json()
    # 100 kg de páprika del almacén a la campaña con el vale de salida (100 × 11.10 = 1,110.00 de material)
    r = cliente.post('/api/almacenes/salidas', json={'fecha': '2026-12-03', 'almacen': 'PRINCIPAL', 'objeto_id': c['objeto_id'],
                                                     'lineas': [{'item_id': m['paprika'], 'cantidad': '100'}]}, headers=cabecera(t))
    assert r.status_code == 201, r.text
    cliente.post(f"/api/agro/campanas/{m['campana']}/cosechas", json={'fecha': '2026-12-03', 'recepcion_id': m['cosecha']['id'], 'almacen': 'PRINCIPAL', 'valor_kilo': '9.5'},
                 headers=cabecera(t))
    r = cliente.post(f"/api/agro/campanas/{m['campana']}/cierre", json={'fecha': '2026-12-05'}, headers=cabecera(t))
    assert (r.status_code, r.json()['estado'], r.json()['cierre']) == (201, 'cerrada', {
        'registro': 'CCA-1', 'fecha': '2026-12-05', 'material': '1110.00', 'mano_obra': '0.00', 'servicio': '0.00', 'cif_variable': '0.00', 'cif_fijo': '0.00',
        'costo': '1110.00', 'kilos': '2000.000', 'valor': '19000.00', 'resultado': '17890.00'})
    assert ejecutar(url_admin_bd, 'SELECT o.estado, c.estado FROM agr_campana c JOIN objeto_costo o ON o.id = c.objeto_costo_id WHERE c.id = %s', (m['campana'],)) == [
        ('cerrado', 'cerrada')]
    r = cliente.post(f"/api/agro/campanas/{m['campana']}/cierre", json={'fecha': '2026-12-06'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'ESTADO', 'mensaje': 'la campaña 2026 del lote L-01 ya está cerrada'})


def test_no_cierra_antes_de_la_ultima_cosecha(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    m = agro.campo(url_admin_bd, cliente, e, t)
    cliente.post(f"/api/agro/campanas/{m['campana']}/cosechas", json={'fecha': '2026-12-04', 'recepcion_id': m['cosecha']['id'], 'almacen': 'PRINCIPAL', 'valor_kilo': '9.5'},
                 headers=cabecera(t))
    r = cliente.post(f"/api/agro/campanas/{m['campana']}/cierre", json={'fecha': '2026-12-03'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'la campaña no puede cerrarse antes de su siembra ni de su última cosecha'})
    assert ejecutar(url_admin_bd, 'SELECT estado FROM agr_campana WHERE id = %s', (m['campana'],)) == [('abierta',)]


def test_campana_de_otra_empresa_404_y_sin_permiso_403(cliente, url_admin_bd):
    e, otra = empresa(url_admin_bd), empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    m = agro.preparar(url_admin_bd, e)
    m.update(agro.campana(cliente, t, m))
    agro.activar(url_admin_bd, otra)
    r = cliente.post(f"/api/agro/campanas/{m['campana']}/cierre", json={'fecha': '2026-12-05'}, headers=cabecera(token(cliente, otra['admin'])))
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'campaña inexistente'})
    r = cliente.post(f"/api/agro/campanas/{m['campana']}/cierre", json={'fecha': '2026-12-05'}, headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))))
    assert (r.status_code, r.json()['codigo']) == (403, 'NX011')
    assert ejecutar(url_admin_bd, 'SELECT estado FROM agr_campana WHERE id = %s', (m['campana'],)) == [('abierta',)]


def test_datos_invalidos_responden_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.post('/api/agro/campanas/no-es-uuid/cierre', json={'fecha': 'ayer', 'otro': 1}, headers=cabecera(token(cliente, e['admin'])))
    assert [x['campo'] for x in r.json()['detalle']] == ['campana_id', 'fecha', 'otro']


def test_sin_token_responde_401(cliente):
    r = cliente.post(f'/api/agro/campanas/{uuid.uuid4()}/cierre', json={})
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
