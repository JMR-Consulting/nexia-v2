from tests.integration.utils import comercial
from tests.integration.utils.datos import cabecera, empresa, token, usuario_con_rol


def _fila(p: dict) -> dict:
    return {k: v for k, v in p.items() if k not in ('lineas', 'produccion', 'embarques', 'revisiones')}


def test_lista_por_fecha_de_embarque_y_filtra_por_estado_y_cliente(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    comercial.activar(url_admin_bd, e)
    comercial.cliente(url_admin_bd, e)
    comercial.cliente(url_admin_bd, e, ruc='20512345671', nombre='Otra Marca S.A.C.')
    t = token(cliente, e['admin'])
    a = comercial.pedido(cliente, t)
    b = comercial.pedido(cliente, t, ruc_cliente='20512345671', po_numero='9001', embarque='2026-12-20')
    cliente.post(f"/api/comercial/pedidos/{b['id']}/aceptacion", json={'fecha': '2026-11-10'}, headers=cabecera(t))
    b = cliente.get(f"/api/comercial/pedidos/{b['id']}", headers=cabecera(t)).json()
    r = cliente.get('/api/comercial/pedidos', headers=cabecera(t))
    assert (r.status_code, r.json()) == (200, [_fila(b), _fila(a)])
    r = cliente.get('/api/comercial/pedidos?estado=negociacion', headers=cabecera(t))
    assert (r.status_code, r.json()) == (200, [_fila(a)])
    r = cliente.get('/api/comercial/pedidos?cliente=20512345671', headers=cabecera(t))
    assert (r.status_code, r.json()) == (200, [_fila(b)])


def test_rol_consulta_ve_la_lista_y_no_ve_pedidos_de_otra_empresa(cliente, url_admin_bd):
    otra = empresa(url_admin_bd)
    comercial.activar(url_admin_bd, otra)
    comercial.cliente(url_admin_bd, otra)
    comercial.pedido(cliente, token(cliente, otra['admin']))
    e = empresa(url_admin_bd)
    comercial.activar(url_admin_bd, e)
    r = cliente.get('/api/comercial/pedidos', headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))))
    assert (r.status_code, r.json()) == (200, [])


def test_filtro_invalido_422_sin_modulo_403_y_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    r = cliente.get('/api/comercial/pedidos', headers=cabecera(t))
    assert (r.status_code, r.json()) == (403, {'codigo': 'MODULO', 'mensaje': 'la empresa no tiene contratado el módulo Comercial y exportación'})
    comercial.activar(url_admin_bd, e)
    for q in ('estado=borrador', 'cliente=20100', "cliente=2010004721' OR '1'='1"):
        r = cliente.get(f'/api/comercial/pedidos?{q}', headers=cabecera(t))
        assert (r.status_code, r.json()['codigo']) == (422, 'DATOS'), q
    assert cliente.get('/api/comercial/pedidos').status_code == 401
