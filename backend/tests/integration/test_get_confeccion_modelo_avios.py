import uuid

from tests.integration.utils import confeccion
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol


def test_lista_los_avios_del_modelo(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, e)
    m = confeccion.polo(url_admin_bd, e)
    boton = confeccion.avio(url_admin_bd, e, 'BOT-18', 'Botón 18L')
    ejecutar(url_admin_bd, "INSERT INTO conf_modelo_avio (empresa_id, modelo_id, item_id, consumo, merma) VALUES (%s,%s,%s,3,2) RETURNING item_id", (e['id'], m, boton))
    r = cliente.get(f'/api/confeccion/modelos/{m}/avios', headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))))
    assert (r.status_code, r.json()) == (200, [{'item_id': boton, 'codigo': 'BOT-18', 'descripcion': 'Botón 18L', 'unidad': 'NIU', 'consumo': '3.0000', 'merma': '2.00'}])


def test_modelo_de_otra_empresa_responde_404(cliente, url_admin_bd):
    a = empresa(url_admin_bd)
    b = empresa(url_admin_bd)
    confeccion.activar(url_admin_bd, b)
    r = cliente.get(f'/api/confeccion/modelos/{confeccion.polo(url_admin_bd, b)}/avios', headers=cabecera(token(cliente, a['admin'])))
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'modelo inexistente'})


def test_sin_token_responde_401(cliente):
    r = cliente.get(f'/api/confeccion/modelos/{uuid.uuid4()}/avios')
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
