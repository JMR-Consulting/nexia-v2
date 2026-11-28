import uuid

from tests.integration.utils import almacenes
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol


def test_cierra_el_proyecto_y_no_se_cierra_dos_veces(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    o = almacenes.objeto(url_admin_bd, e)
    t = token(cliente, e['admin'])
    r = cliente.post(f'/api/costos/objetos/{o}/cerrar', params={'periodo': '2026-11'}, headers=cabecera(t))
    assert (r.status_code, r.json()['estado'], r.json()['cerrado_en_periodo']) == (200, 'cerrado', '2026-11')
    r = cliente.post(f'/api/costos/objetos/{o}/cerrar', headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'ESTADO', 'mensaje': 'la orden PRY-001 ya está cerrado'})


def test_sin_permiso_sigue_abierto(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    o = almacenes.objeto(url_admin_bd, e)
    r = cliente.post(f'/api/costos/objetos/{o}/cerrar', headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))))
    assert (r.status_code, r.json()['codigo']) == (403, 'NX011')
    assert ejecutar(url_admin_bd, 'SELECT estado FROM objeto_costo WHERE id = %s', (o,)) == [('abierto',)]


def test_proyecto_de_otra_empresa_responde_404(cliente, url_admin_bd):
    a = empresa(url_admin_bd)
    b = empresa(url_admin_bd)
    o = almacenes.objeto(url_admin_bd, b)
    r = cliente.post(f'/api/costos/objetos/{o}/cerrar', headers=cabecera(token(cliente, a['admin'])))
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'orden o proyecto inexistente'})
    assert ejecutar(url_admin_bd, 'SELECT estado FROM objeto_costo WHERE id = %s', (o,)) == [('abierto',)]


def test_sin_token_responde_401(cliente):
    r = cliente.post(f'/api/costos/objetos/{uuid.uuid4()}/cerrar')
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
