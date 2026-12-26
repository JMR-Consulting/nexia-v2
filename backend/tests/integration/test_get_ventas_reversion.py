import uuid

from tests.integration.utils.cpe import configurar_emisor
from tests.integration.utils.datos import cabecera, empresa, token
from tests.integration.utils.percepciones import retencion_aceptada


def test_detalle_y_de_otra_empresa_404(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    configurar_emisor(cliente, t)
    rt = retencion_aceptada(cliente, t, url_admin_bd, e)
    b = cliente.post('/api/ventas/reversiones', headers=cabecera(t), json={'comprobantes': [{'tipo': '20', 'comprobante_id': rt['id'], 'motivo': 'Error'}]}).json()
    r = cliente.get(f"/api/ventas/reversiones/{b['id']}", headers=cabecera(t))
    assert (r.status_code, r.json()) == (200, b)
    r = cliente.get(f"/api/ventas/reversiones/{b['id']}", headers=cabecera(token(cliente, empresa(url_admin_bd)['admin'])))
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'resumen de reversiones inexistente'})


def test_id_invalido_422_y_sin_token_401(cliente, url_admin_bd):
    t = token(cliente, empresa(url_admin_bd)['admin'])
    assert cliente.get('/api/ventas/reversiones/no-es-uuid', headers=cabecera(t)).status_code == 422
    r = cliente.get(f'/api/ventas/reversiones/{uuid.uuid4()}')
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
