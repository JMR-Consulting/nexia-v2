"""POST /api/caja-negocio/conceptos: crea un botón de venta o de gasto (D-259)."""
from tests.integration.utils.datos import (
    cabecera,
    ejecutar,
    empresa,
    token,
    usuario_con_rol,
)

URL = '/api/caja-negocio/conceptos'


def test_crea_conceptos_con_y_sin_precio(cliente, url_admin_bd):
    e = empresa(url_admin_bd, edicion='micro')
    t = token(cliente, e['admin'])
    r = cliente.post(URL, headers=cabecera(t), json={'tipo': 'venta', 'nombre': ' Corte y barba ', 'precio': '35.00'})
    c = r.json()
    assert (r.status_code, {k: v for k, v in c.items() if k != 'id'}) == (201, {'tipo': 'venta', 'nombre': 'Corte y barba', 'precio': '35.00', 'activo': True})
    r = cliente.post(URL, headers=cabecera(t), json={'tipo': 'gasto', 'nombre': 'Corte y barba'})
    assert (r.status_code, r.json()['precio']) == (201, None)
    r = cliente.post(URL, headers=cabecera(t), json={'tipo': 'venta', 'nombre': 'CORTE Y BARBA'})
    assert (r.status_code, r.json()) == (409, {'codigo': 'DUPLICADO', 'mensaje': 'ya existe el concepto de venta CORTE Y BARBA'})
    assert ejecutar(url_admin_bd, 'SELECT tipo, nombre FROM cjn_concepto WHERE empresa_id = %s ORDER BY tipo', (e['id'],)) == [
        ('gasto', 'Corte y barba'), ('venta', 'Corte y barba')]


def test_datos_invalidos_sin_permiso_y_sin_token(cliente, url_admin_bd):
    e = empresa(url_admin_bd, edicion='micro')
    t = token(cliente, e['admin'])
    for cuerpo in ({'tipo': 'compra', 'nombre': 'Corte'}, {'tipo': 'venta', 'nombre': 'C'}, {'tipo': 'venta', 'nombre': 'x' * 61},
                   {'tipo': 'venta', 'nombre': 'Corte', 'precio': '0'}, {'tipo': 'venta', 'nombre': 'Corte', 'precio': '-5'},
                   {'tipo': 'venta', 'nombre': 'Corte', 'extra': 1}, {'nombre': 'Corte'}):
        assert cliente.post(URL, headers=cabecera(t), json=cuerpo).status_code == 422, cuerpo
    r = cliente.post(URL, headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))), json={'tipo': 'venta', 'nombre': 'Corte'})
    assert (r.status_code, r.json()['codigo']) == (403, 'NX011')
    assert cliente.post(URL, json={'tipo': 'venta', 'nombre': 'Corte'}).status_code == 401
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM cjn_concepto WHERE empresa_id = %s', (e['id'],)) == [(0,)]
