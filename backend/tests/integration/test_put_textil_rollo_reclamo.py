import uuid

from tests.integration.utils import textil
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol

NC = {'nota_credito': 'fc01-88', 'descuento': '450.00'}


def _rechazado(cliente, url, e):
    p, t = textil.enviada(cliente, url, e)
    textil.defectos(url, e)
    rs = textil.recepcion(cliente, t, p, [{'numero': 'R-1', 'kilos': '198'}, {'numero': 'R-2', 'kilos': '197'}])['rollos']
    r = cliente.put(f"/api/textil/rollos/{rs[0]['id']}/auditoria", json={'dictamen': 'rechazado', 'defectos': [{'codigo': 'MAN', 'cantidad': 14}]}, headers=cabecera(t))
    return t, r.json(), rs[1]


def test_el_taller_atiende_el_reclamo_con_nota_de_credito(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t, x, otro = _rechazado(cliente, url_admin_bd, e)
    r = cliente.put(f"/api/textil/rollos/{x['id']}/reclamo", json=NC, headers=cabecera(t))
    assert (r.status_code, r.json()) == (200, {**x, 'reclamo': 'atendido', 'nota_credito': 'FC01-88', 'descuento': '450.00'})
    assert ejecutar(url_admin_bd, 'SELECT reclamo, nota_credito, descuento::text FROM tex_rollo WHERE id = %s', (x['id'],)) == [('atendido', 'FC01-88', '450.00')]
    assert ejecutar(url_admin_bd, 'SELECT reclamo, nota_credito FROM tex_rollo WHERE id = %s', (otro['id'],)) == [(None, None)]


def test_sin_reclamo_pendiente_409_formatos_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t, x, otro = _rechazado(cliente, url_admin_bd, e)
    r = cliente.put(f"/api/textil/rollos/{otro['id']}/reclamo", json=NC, headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'ESTADO', 'mensaje': 'el rollo R-2 no tiene un reclamo pendiente'})
    url = f"/api/textil/rollos/{x['id']}/reclamo"
    for cuerpo in ({**NC, 'nota_credito': '88'}, {**NC, 'descuento': '-1'}, {**NC, 'descuento': '1.001'}, {'nota_credito': 'FC01-88'}, {**NC, 'extra': 1}):
        r = cliente.put(url, json=cuerpo, headers=cabecera(t))
        assert (r.status_code, r.json()['codigo']) == (422, 'DATOS'), cuerpo
    assert cliente.put(url, json=NC, headers=cabecera(t)).status_code == 200
    r = cliente.put(url, json={**NC, 'descuento': '1'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'ESTADO', 'mensaje': 'el rollo R-1 no tiene un reclamo pendiente'})
    assert ejecutar(url_admin_bd, 'SELECT descuento::text FROM tex_rollo WHERE id = %s', (x['id'],)) == [('450.00',)]


def test_otra_empresa_404_sin_permiso_de_auditor_403_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    _, x, _ = _rechazado(cliente, url_admin_bd, e)
    otra = empresa(url_admin_bd)
    textil.activar(url_admin_bd, otra)
    for i in (x['id'], str(uuid.uuid4())):
        r = cliente.put(f'/api/textil/rollos/{i}/reclamo', json=NC, headers=cabecera(token(cliente, otra['admin'])))
        assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'rollo inexistente'})
    url = f"/api/textil/rollos/{x['id']}/reclamo"
    assert cliente.put(url, json=NC, headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'jefe_taller')))).status_code == 403
    assert cliente.put(url, json=NC).status_code == 401
    assert ejecutar(url_admin_bd, 'SELECT reclamo FROM tex_rollo WHERE id = %s', (x['id'],)) == [('pendiente',)]
