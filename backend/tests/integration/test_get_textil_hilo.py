import uuid

from tests.integration.utils import textil
from tests.integration.utils.datos import cabecera, empresa, token


def test_detalle_del_lote(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = textil.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    x = textil.ingreso(cliente, t, m)
    r = cliente.get(f"/api/textil/hilos/{x['id']}", headers=cabecera(t))
    assert (r.status_code, r.json()) == (200, x)


def test_otra_empresa_404_uuid_invalido_422_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = textil.preparar(url_admin_bd, e)
    x = textil.ingreso(cliente, token(cliente, e['admin']), m)
    otra = empresa(url_admin_bd)
    textil.activar(url_admin_bd, otra)
    t = token(cliente, otra['admin'])
    for i in (x['id'], str(uuid.uuid4())):
        r = cliente.get(f'/api/textil/hilos/{i}', headers=cabecera(t))
        assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'lote de hilo inexistente'})
    assert cliente.get('/api/textil/hilos/IHL-1', headers=cabecera(t)).status_code == 422
    assert cliente.get(f"/api/textil/hilos/{x['id']}").status_code == 401
