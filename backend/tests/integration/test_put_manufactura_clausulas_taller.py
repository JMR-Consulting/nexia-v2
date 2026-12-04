from tests.integration.utils import manufactura
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol

CLAUSULAS = ['La guía y la factura deben indicar el número de la orden de servicio.', 'Adjuntar el reporte de calidad al despachar.']


def test_reemplaza_las_clausulas_en_su_orden(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    manufactura.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    r = cliente.put('/api/manufactura/clausulas-taller', json={'clausulas': CLAUSULAS}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (200, [{'orden': 1, 'texto': CLAUSULAS[0]}, {'orden': 2, 'texto': CLAUSULAS[1]}])
    r = cliente.put('/api/manufactura/clausulas-taller', json={'clausulas': ["  Confirmar la fecha de despacho <b>'; DROP TABLE x;--  "]}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (200, [{'orden': 1, 'texto': "Confirmar la fecha de despacho <b>'; DROP TABLE x;--"}])
    assert ejecutar(url_admin_bd, 'SELECT orden, texto FROM mfg_clausula_taller WHERE empresa_id = %s', (e['id'],)) == [(1, "Confirmar la fecha de despacho <b>'; DROP TABLE x;--")]
    r = cliente.put('/api/manufactura/clausulas-taller', json={'clausulas': []}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (200, [])


def test_datos_invalidos_422_consulta_403_sin_modulo_403_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    manufactura.activar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    for cuerpo in ({'clausulas': ['Cort']}, {'clausulas': ['x' * 301]}, {'clausulas': ['Cláusula válida'] * 31}, {}, {'clausulas': CLAUSULAS, 'x': 1}, {'clausulas': 'texto'}):
        assert (cliente.put('/api/manufactura/clausulas-taller', json=cuerpo, headers=cabecera(t)).status_code, str(cuerpo)[:40]) == (422, str(cuerpo)[:40])
    c = token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))
    assert cliente.put('/api/manufactura/clausulas-taller', json={'clausulas': CLAUSULAS}, headers=cabecera(c)).status_code == 403
    sin = empresa(url_admin_bd)
    r = cliente.put('/api/manufactura/clausulas-taller', json={'clausulas': CLAUSULAS}, headers=cabecera(token(cliente, sin['admin'])))
    assert (r.status_code, r.json()) == (403, {'codigo': 'MODULO', 'mensaje': 'la empresa no tiene contratado el módulo Manufactura'})
    assert cliente.put('/api/manufactura/clausulas-taller', json={'clausulas': CLAUSULAS}).status_code == 401
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM mfg_clausula_taller WHERE empresa_id = %s', (e['id'],)) == [(0,)]
