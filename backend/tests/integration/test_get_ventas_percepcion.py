import uuid

from tests.integration.utils import tesoreria
from tests.integration.utils.cpe import configurar_emisor
from tests.integration.utils.datos import cabecera, empresa, token
from tests.integration.utils.percepciones import cobro_con_percepcion
from tests.integration.utils.ventas import maestros


def test_detalle_del_comprobante_y_de_otra_empresa_404(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    configurar_emisor(cliente, t)
    a = cobro_con_percepcion(cliente, t, m, tesoreria.cuenta(url_admin_bd, e))
    p = cliente.post('/api/ventas/percepciones', headers=cabecera(t), json={'serie': 'P001', 'regimen': '01', 'cobros': [a['id']]}).json()
    r = cliente.get(f"/api/ventas/percepciones/{p['id']}", headers=cabecera(t))
    assert (r.status_code, r.json()) == (200, p)
    r = cliente.get(f"/api/ventas/percepciones/{p['id']}", headers=cabecera(token(cliente, empresa(url_admin_bd)['admin'])))
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'comprobante de percepción inexistente'})


def test_id_invalido_422_y_sin_token_401(cliente, url_admin_bd):
    t = token(cliente, empresa(url_admin_bd)['admin'])
    assert cliente.get('/api/ventas/percepciones/no-es-uuid', headers=cabecera(t)).status_code == 422
    r = cliente.get(f'/api/ventas/percepciones/{uuid.uuid4()}')
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
