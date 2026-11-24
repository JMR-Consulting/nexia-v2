from tests.integration.utils.contable import asiento
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol


def test_extorno_invierte_lineas_y_marca_el_original(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    a = asiento(cliente, t)
    r = cliente.post(f"/api/contabilidad/asientos/{a['id']}/extorno", headers=cabecera(t), json={'fecha': '2026-11-15', 'glosa': 'Extorno por error'})
    cuerpo = r.json()
    assert r.status_code == 201
    assert cuerpo == {'id': cuerpo['id'], 'fecha': '2026-11-15', 'periodo': '2026-11', 'origen': 'extorno', 'estado': 'contabilizado', 'glosa': 'Extorno por error',
                      'serie': 'MAN', 'numero': 1, 'extorna_asiento_id': a['id'], 'total': '1000.00',
                      'lineas': [{**a['lineas'][0], 'cargo': '0.00', 'abono': '1000.00'}, {**a['lineas'][1], 'cargo': '1000.00', 'abono': '0.00'}]}
    assert ejecutar(url_admin_bd, 'SELECT estado FROM asiento WHERE id = %s', (a['id'],)) == [('extornado',)]


def test_segundo_extorno_responde_409(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    a = asiento(cliente, t)
    cliente.post(f"/api/contabilidad/asientos/{a['id']}/extorno", headers=cabecera(t), json={'fecha': '2026-11-15', 'glosa': 'Extorno'})
    r = cliente.post(f"/api/contabilidad/asientos/{a['id']}/extorno", headers=cabecera(t), json={'fecha': '2026-11-16', 'glosa': 'Extorno otra vez'})
    assert r.status_code == 409
    assert r.json() == {'codigo': 'NX116', 'mensaje': 'solo se extorna un asiento contabilizado'}


def test_extornar_sin_permiso_responde_403(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    a = asiento(cliente, token(cliente, e['admin']))
    c = usuario_con_rol(url_admin_bd, e['id'], 'consulta')
    r = cliente.post(f"/api/contabilidad/asientos/{a['id']}/extorno", headers=cabecera(token(cliente, c)), json={'fecha': '2026-11-15', 'glosa': 'Extorno'})
    assert r.status_code == 403
    assert r.json() == {'codigo': 'NX011', 'mensaje': 'registrar un asiento extorno exige el permiso contabilidad.asiento.extornar'}
    assert ejecutar(url_admin_bd, 'SELECT estado FROM asiento WHERE id = %s', (a['id'],)) == [('contabilizado',)]


def test_extornar_asiento_de_otra_empresa_no_lo_toca(cliente, url_admin_bd):
    a_emp = empresa(url_admin_bd)
    b_emp = empresa(url_admin_bd)
    a = asiento(cliente, token(cliente, a_emp['admin']))
    r = cliente.post(f"/api/contabilidad/asientos/{a['id']}/extorno", headers=cabecera(token(cliente, b_emp['admin'])), json={'fecha': '2026-11-15', 'glosa': 'Extorno ajeno'})
    assert r.status_code == 404
    assert r.json() == {'codigo': 'NX132', 'mensaje': 'asiento inexistente'}
    assert ejecutar(url_admin_bd, 'SELECT estado FROM asiento WHERE id = %s', (a['id'],)) == [('contabilizado',)]
