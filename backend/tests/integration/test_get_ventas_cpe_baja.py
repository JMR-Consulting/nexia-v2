import uuid

from tests.integration.utils.cpe import aceptada, configurar_emisor, venta
from tests.integration.utils.datos import cabecera, empresa, token
from tests.integration.utils.ventas import maestros


def test_detalle_de_la_comunicacion(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    configurar_emisor(cliente, t)
    f = venta(cliente, t, m)
    aceptada(cliente, t, url_admin_bd, f['id'])
    b = cliente.post('/api/ventas/cpe/bajas', headers=cabecera(t), json={'documentos': [{'venta_id': f['id'], 'motivo': 'Error en el RUC'}]}).json()
    r = cliente.get(f"/api/ventas/cpe/bajas/{b['id']}", headers=cabecera(t))
    assert (r.status_code, r.json()) == (200, b)


def test_inexistente_o_de_otra_empresa_responde_404(cliente, url_admin_bd):
    a = empresa(url_admin_bd)
    b = empresa(url_admin_bd)
    tb = token(cliente, b['admin'])
    configurar_emisor(cliente, tb)
    f = venta(cliente, tb, maestros(url_admin_bd, b))
    aceptada(cliente, tb, url_admin_bd, f['id'])
    x = cliente.post('/api/ventas/cpe/bajas', headers=cabecera(tb), json={'documentos': [{'venta_id': f['id'], 'motivo': 'Error'}]}).json()
    ta = token(cliente, a['admin'])
    for i in (x['id'], str(uuid.uuid4())):
        r = cliente.get(f'/api/ventas/cpe/bajas/{i}', headers=cabecera(ta))
        assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'comunicación de baja inexistente'})


def test_identificador_mal_formado_422_y_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.get("/api/ventas/cpe/bajas/1'%20OR%201=1", headers=cabecera(token(cliente, e['admin'])))
    assert (r.status_code, r.json()['detalle'][0]['campo']) == (422, 'baja_id')
    r = cliente.get(f'/api/ventas/cpe/bajas/{uuid.uuid4()}')
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
