"""PUT /api/caja-negocio/conceptos/{id}: cambia el nombre o el precio de un concepto o lo desactiva (D-259)."""
from tests.integration.utils import caja_negocio
from tests.integration.utils.datos import (
    cabecera,
    ejecutar,
    empresa,
    token,
    usuario_con_rol,
)

URL = '/api/caja-negocio/conceptos/{}'


def test_cambia_precio_nombre_y_lo_desactiva_sin_tocar_los_demas(cliente, url_admin_bd):
    e = empresa(url_admin_bd, edicion='micro')
    t = token(cliente, e['admin'])
    ids = caja_negocio.negocio(cliente, t)
    r = cliente.put(URL.format(ids['corte']), headers=cabecera(t), json={'nombre': 'Corte clásico', 'precio': '28.00', 'activo': False})
    assert (r.status_code, r.json()) == (200, {'id': ids['corte'], 'tipo': 'venta', 'nombre': 'Corte clásico', 'precio': '28.00', 'activo': False})
    r = cliente.put(URL.format(ids['corte']), headers=cabecera(t), json={'nombre': 'Tinte', 'activo': True})
    assert (r.status_code, r.json()) == (409, {'codigo': 'DUPLICADO', 'mensaje': 'ya existe el concepto de venta Tinte'})
    assert ejecutar(url_admin_bd, 'SELECT nombre, precio::text, activo FROM cjn_concepto WHERE empresa_id = %s ORDER BY nombre', (e['id'],)) == [
        ('Corte clásico', '28.00', False), ('Luz', None, True), ('Tinte', None, True)]


def test_inexistente_o_de_otra_empresa_datos_invalidos_y_permisos(cliente, url_admin_bd):
    e = empresa(url_admin_bd, edicion='micro')
    t = token(cliente, e['admin'])
    ids = caja_negocio.negocio(cliente, t)
    t2 = token(cliente, empresa(url_admin_bd, edicion='micro')['admin'])
    r = cliente.put(URL.format(ids['corte']), headers=cabecera(t2), json={'nombre': 'Robado', 'activo': True})
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'concepto inexistente'})
    for cuerpo in ({'nombre': 'Corte'}, {'nombre': 'Corte', 'activo': 'tal vez'}, {'nombre': 'Corte', 'activo': True, 'tipo': 'gasto'}):
        assert cliente.put(URL.format(ids['corte']), headers=cabecera(t), json=cuerpo).status_code == 422, cuerpo
    assert cliente.put(URL.format('x'), headers=cabecera(t), json={'nombre': 'Corte', 'activo': True}).status_code == 422
    r = cliente.put(URL.format(ids['corte']), headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))), json={'nombre': 'Corte', 'activo': True})
    assert (r.status_code, r.json()['codigo']) == (403, 'NX011')
    assert cliente.put(URL.format(ids['corte']), json={'nombre': 'Corte', 'activo': True}).status_code == 401
    assert ejecutar(url_admin_bd, "SELECT nombre, activo FROM cjn_concepto WHERE id = %s", (ids['corte'],)) == [('Corte', True)]
