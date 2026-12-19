import uuid

from tests.integration.utils import planillas
from tests.integration.utils.datos import cabecera, empresa, token, usuario_con_rol


def test_devuelve_la_ficha_y_404_si_aun_no_la_tiene(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    planillas.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    planillas.contrato(url_admin_bd, e, '41234567', 'Ana Torres', '3000.00')
    i = planillas.trabajador_id(url_admin_bd, e, '41234567')
    # D-229: el rol de consulta ya no ve la ficha; la ve quien tiene permiso de consulta de planillas (rol contador)
    r = cliente.get(f'/api/planillas/trabajadores/{i}/ficha', headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))))
    assert (r.status_code, r.json()) == (403, {'codigo': 'NX011', 'mensaje': 'se requiere el permiso planillas.planilla.consultar (367)'})
    c = token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'contador'))
    r = cliente.get(f'/api/planillas/trabajadores/{i}/ficha', headers=cabecera(c))
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'el trabajador aún no tiene ficha del T-Registro'})
    y = cliente.put(f'/api/planillas/trabajadores/{i}/ficha', headers=cabecera(t), json=planillas.FICHA).json()
    r = cliente.get(f'/api/planillas/trabajadores/{i}/ficha', headers=cabecera(c))
    assert (r.status_code, r.json()) == (200, y)


def test_otra_empresa_404_id_invalido_422_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    planillas.activar(url_admin_bd, e)
    planillas.contrato(url_admin_bd, e, '41234567', 'Ana Torres', '3000.00')
    i = planillas.trabajador_id(url_admin_bd, e, '41234567')
    otra = empresa(url_admin_bd)
    planillas.activar(url_admin_bd, otra)
    for x in (i, str(uuid.uuid4())):
        r = cliente.get(f'/api/planillas/trabajadores/{x}/ficha', headers=cabecera(token(cliente, otra['admin'])))
        assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'trabajador inexistente'})
    assert cliente.get('/api/planillas/trabajadores/abc/ficha', headers=cabecera(token(cliente, e['admin']))).status_code == 422
    assert cliente.get(f'/api/planillas/trabajadores/{i}/ficha').status_code == 401
