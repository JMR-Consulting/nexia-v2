import uuid

from tests.integration.utils import confeccion
from tests.integration.utils.datos import cabecera, empresa, token


def test_devuelve_el_modelo_con_su_ruta_en_orden(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    b = confeccion.operacion(url_admin_bd, e, 'PEG-CUE', 'Pegar cuello', 'recubridora', '0.600', '0.0900')
    a = confeccion.operacion(url_admin_bd, e, 'CER-HOM', 'Cerrar hombros', 'remalladora', '0.350', '0.0500')
    m = confeccion.modelo(url_admin_bd, e, 'POLO-B01', [a, b])
    r = cliente.get(f'/api/confeccion/modelos/{m}', headers=cabecera(token(cliente, e['admin'])))
    assert r.status_code == 200
    assert [(x['secuencia'], x['codigo'], x['minutos']) for x in r.json()['ruta']] == [(1, 'CER-HOM', '0.350'), (2, 'PEG-CUE', '0.600')]


def test_modelo_de_otra_empresa_responde_404(cliente, url_admin_bd):
    a = empresa(url_admin_bd)
    b = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, b)
    m = confeccion.modelo(url_admin_bd, b, 'P1', [confeccion.operacion(url_admin_bd, b, 'X', 'X')])
    r = cliente.get(f'/api/confeccion/modelos/{m}', headers=cabecera(token(cliente, a['admin'])))
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'modelo inexistente'})


def test_sin_token_responde_401(cliente):
    r = cliente.get(f'/api/confeccion/modelos/{uuid.uuid4()}')
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
