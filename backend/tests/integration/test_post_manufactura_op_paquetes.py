import uuid

from tests.integration.utils import manufactura
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol


def _paquete(numero, talla, desde, hasta):
    return {'numero': numero, 'color': 'NAVY', 'talla': talla, 'desde': desde, 'hasta': hasta, 'cantidad': hasta - desde + 1, 'partida': '94981',
            'habilitado': '2026-12-02', 'talleres': []}


def test_habilita_paquetes_por_color_y_talla_con_numeracion_corrida(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = manufactura.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    o = manufactura.op(cliente, t, m)
    manufactura.con_tallas(cliente, t, o)
    r = cliente.post(f"/api/manufactura/ops/{o['id']}/paquetes", json={'fecha': '2026-12-02', 'tamano': 150, 'partida': '94981'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (201, [_paquete(1, 'S', 1, 150), _paquete(2, 'S', 151, 300), _paquete(3, 'M', 301, 450), _paquete(4, 'M', 451, 600),
                                               _paquete(5, 'M', 601, 700), _paquete(6, 'L', 701, 850), _paquete(7, 'L', 851, 1000)])
    assert ejecutar(url_admin_bd, 'SELECT count(*), sum(cantidad) FROM mfg_paquete WHERE empresa_id = %s', (e['id'],)) == [(7, 1000)]
    # se vuelve a habilitar con otro tamaño y el orden de tallas que pide el usuario
    r = cliente.post(f"/api/manufactura/ops/{o['id']}/paquetes", json={'fecha': '2026-12-02', 'tamano': 400, 'orden_tallas': ['l', 'M']}, headers=cabecera(t))
    sin = lambda p: {**p, 'partida': None}
    assert (r.status_code, r.json()) == (201, [sin(_paquete(1, 'L', 1, 300)), sin(_paquete(2, 'M', 301, 700)), sin(_paquete(3, 'S', 701, 1000))])
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM mfg_paquete WHERE empresa_id = %s', (e['id'],)) == [(3,)]


def test_no_se_vuelve_a_habilitar_con_paquetes_en_el_taller_ni_sin_tallas(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = manufactura.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    o = manufactura.op(cliente, t, m)
    url = f"/api/manufactura/ops/{o['id']}/paquetes"
    r = cliente.post(url, json={'fecha': '2026-12-02', 'tamano': 30}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'la OP OPR-1 no tiene su distribución por color y talla'})
    manufactura.con_paquetes(cliente, t, o)
    manufactura.cortado(cliente, t, o)
    s = manufactura.orden_servicio(cliente, t, o)
    cliente.post(f"/api/manufactura/ordenes-servicio/{s['id']}/envios", json={'fecha': '2026-12-04', 'guia': 'T001-15', 'paquetes': [1]}, headers=cabecera(t))
    r = cliente.post(url, json={'fecha': '2026-12-02', 'tamano': 30}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'ESTADO', 'mensaje': 'la OP OPR-1 ya tiene paquetes enviados a un taller: no se vuelve a habilitar'})
    r = cliente.post(url, json={'fecha': '2026-11-30', 'tamano': 30}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'el habilitado no puede ser anterior a la OP'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM mfg_paquete WHERE empresa_id = %s', (e['id'],)) == [(7,)]


def test_datos_invalidos_422_otra_empresa_404_consulta_403_sin_modulo_403_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = manufactura.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    o = manufactura.op(cliente, t, m)
    manufactura.con_tallas(cliente, t, o)
    url = f"/api/manufactura/ops/{o['id']}/paquetes"
    for cuerpo in ({'fecha': '2026-12-02', 'tamano': 0}, {'fecha': '2026-12-02', 'tamano': 501}, {'fecha': '2026-12-02', 'tamano': 30, 'partida': "94'--"},
                   {'fecha': '2026-12-02'}, {'fecha': '2026-12-02', 'tamano': 30, 'x': 1}, {'fecha': 'hoy', 'tamano': 30}):
        assert (cliente.post(url, json=cuerpo, headers=cabecera(t)).status_code, cuerpo) == (422, cuerpo)
    otra = empresa(url_admin_bd)
    manufactura.activar(url_admin_bd, otra)
    for i in (o['id'], str(uuid.uuid4())):
        r = cliente.post(f'/api/manufactura/ops/{i}/paquetes', json={'fecha': '2026-12-02', 'tamano': 30}, headers=cabecera(token(cliente, otra['admin'])))
        assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'OP inexistente'})
    assert cliente.post(url, json={'fecha': '2026-12-02', 'tamano': 30}, headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta')))).status_code == 403
    sin = empresa(url_admin_bd)
    r = cliente.post(url, json={'fecha': '2026-12-02', 'tamano': 30}, headers=cabecera(token(cliente, sin['admin'])))
    assert (r.status_code, r.json()) == (403, {'codigo': 'MODULO', 'mensaje': 'la empresa no tiene contratado el módulo Manufactura'})
    assert cliente.post(url, json={'fecha': '2026-12-02', 'tamano': 30}).status_code == 401
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM mfg_paquete WHERE empresa_id = %s', (e['id'],)) == [(0,)]
