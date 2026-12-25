import uuid
from datetime import datetime
from zoneinfo import ZoneInfo

from tests.integration.utils.cpe import configurar_emisor
from tests.integration.utils.datos import cabecera, empresa, token
from tests.integration.utils.guias import guia
from tests.integration.utils.ventas import maestros

HOY = datetime.now(ZoneInfo('America/Lima')).date().isoformat()


def test_devuelve_la_guia_con_sus_lineas(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    configurar_emisor(cliente, t)
    g = guia(cliente, t, m, HOY)
    r = cliente.get(f"/api/ventas/guias/{g['id']}", headers=cabecera(t))
    assert (r.status_code, r.json()) == (200, g)


def test_guia_de_otra_empresa_o_inexistente_404(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    configurar_emisor(cliente, t)
    g = guia(cliente, t, m, HOY)
    otra = token(cliente, empresa(url_admin_bd)['admin'])
    for tk, gid in ((otra, g['id']), (t, str(uuid.uuid4()))):
        r = cliente.get(f'/api/ventas/guias/{gid}', headers=cabecera(tk))
        assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'guía inexistente'})


def test_identificador_invalido_422_y_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    assert cliente.get("/api/ventas/guias/1' OR '1'='1", headers=cabecera(t)).status_code == 422
    r = cliente.get(f'/api/ventas/guias/{uuid.uuid4()}')
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
