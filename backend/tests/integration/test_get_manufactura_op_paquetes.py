import uuid

from tests.integration.utils import manufactura
from tests.integration.utils.datos import cabecera, empresa, token, usuario_con_rol


def test_paquetes_de_la_op_con_su_recorrido_por_el_taller(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = manufactura.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    o = manufactura.op(cliente, t, m)
    manufactura.con_paquetes(cliente, t, o, tamano=500)
    manufactura.cortado(cliente, t, o)
    s = manufactura.orden_servicio(cliente, t, o)
    r = cliente.post(f"/api/manufactura/ordenes-servicio/{s['id']}/envios", json={'fecha': '2026-12-04', 'guia': 'T001-15', 'paquetes': [1, 2]}, headers=cabecera(t))
    envio = r.json()['paquetes'][0]['envio_id']
    cliente.post(f"/api/manufactura/ordenes-servicio/{s['id']}/devoluciones", json={'fecha': '2026-12-08', 'guia': 'EG01-88', 'paquetes': [{'numero': 1, 'buenas': 295, 'segunda': 5}]},
                 headers=cabecera(t))
    r = cliente.get(f"/api/manufactura/ops/{o['id']}/paquetes", headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))))
    base = {'color': 'NAVY', 'partida': '94981', 'habilitado': '2026-12-02'}
    viaje = {'orden': 'OST-1', 'etapa': 'COSTURA', 'enviado': '2026-12-04', 'guia_envio': 'T001-15', 'envio_id': envio}
    assert (r.status_code, r.json()) == (200, [
        {'numero': 1, 'talla': 'S', 'desde': 1, 'hasta': 300, 'cantidad': 300, **base, 'talleres': [
            {**viaje, 'devuelto': '2026-12-08', 'guia_devolucion': 'EG01-88', 'buenas': 295, 'segunda': 5, 'merma': 0, 'estado': 'devuelto'}]},
        {'numero': 2, 'talla': 'M', 'desde': 301, 'hasta': 700, 'cantidad': 400, **base, 'talleres': [
            {**viaje, 'devuelto': None, 'guia_devolucion': None, 'buenas': None, 'segunda': None, 'merma': None, 'estado': 'en_taller'}]},
        {'numero': 3, 'talla': 'L', 'desde': 701, 'hasta': 1000, 'cantidad': 300, **base, 'talleres': []}])


def test_otra_empresa_404_uuid_invalido_422_sin_modulo_403_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = manufactura.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    o = manufactura.op(cliente, t, m)
    r = cliente.get(f"/api/manufactura/ops/{o['id']}/paquetes", headers=cabecera(t))
    assert (r.status_code, r.json()) == (200, [])
    otra = empresa(url_admin_bd)
    manufactura.activar(url_admin_bd, otra)
    for i in (o['id'], str(uuid.uuid4())):
        r = cliente.get(f'/api/manufactura/ops/{i}/paquetes', headers=cabecera(token(cliente, otra['admin'])))
        assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'OP inexistente'})
    assert cliente.get("/api/manufactura/ops/x' OR 1=1--/paquetes", headers=cabecera(t)).status_code == 422
    sin = empresa(url_admin_bd)
    r = cliente.get(f"/api/manufactura/ops/{o['id']}/paquetes", headers=cabecera(token(cliente, sin['admin'])))
    assert (r.status_code, r.json()) == (403, {'codigo': 'MODULO', 'mensaje': 'la empresa no tiene contratado el módulo Manufactura'})
    assert cliente.get(f"/api/manufactura/ops/{o['id']}/paquetes").status_code == 401
