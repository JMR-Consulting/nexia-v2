from tests.integration.utils import manufactura
from tests.integration.utils.datos import cabecera, empresa, token, usuario_con_rol


def test_lista_las_ordenes_de_la_empresa_por_estado(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = manufactura.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    o = manufactura.op(cliente, t, m)
    s = manufactura.orden_servicio(cliente, t, o)
    otra = empresa(url_admin_bd)
    manufactura.activar(url_admin_bd, otra)
    c = token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))
    fila = {k: v for k, v in manufactura.orden_esperada(s['id'], o).items() if k not in ('tallas', 'paquetes', 'movimiento', 'liquidacion', 'facturas', 'control')}
    r = cliente.get('/api/manufactura/ordenes-servicio', headers=cabecera(c))
    assert (r.status_code, r.json()) == (200, [fila])
    r = cliente.get('/api/manufactura/ordenes-servicio?estado=emitida', headers=cabecera(c))
    assert (r.status_code, r.json()) == (200, [fila])
    r = cliente.get('/api/manufactura/ordenes-servicio?estado=liquidada', headers=cabecera(c))
    assert (r.status_code, r.json()) == (200, [])
    r = cliente.get('/api/manufactura/ordenes-servicio', headers=cabecera(token(cliente, otra['admin'])))
    assert (r.status_code, r.json()) == (200, [])


def test_estado_invalido_422_sin_modulo_403_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    manufactura.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    for estado in ('cerrada', "emitida' OR '1'='1"):
        assert cliente.get('/api/manufactura/ordenes-servicio', params={'estado': estado}, headers=cabecera(t)).status_code == 422
    sin = empresa(url_admin_bd)
    r = cliente.get('/api/manufactura/ordenes-servicio', headers=cabecera(token(cliente, sin['admin'])))
    assert (r.status_code, r.json()) == (403, {'codigo': 'MODULO', 'mensaje': 'la empresa no tiene contratado el módulo Manufactura'})
    r = cliente.get('/api/manufactura/ordenes-servicio')
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
