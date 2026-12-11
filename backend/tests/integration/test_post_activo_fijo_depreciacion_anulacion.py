import uuid

from tests.integration.utils import activo_fijo as af
from tests.integration.utils.compras import lineas_asiento
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol

URL = '/api/activo-fijo/depreciaciones'


def test_anula_la_ultima_revierte_su_asiento_y_el_periodo_se_vuelve_a_calcular(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    af.activo(cliente, t)
    af.depreciar(cliente, t, '2026-01')
    d = af.depreciar(cliente, t, '2026-02')
    r = cliente.post(f"{URL}/{d['id']}/anulacion", json={'motivo': 'faltaba registrar el montacargas'}, headers=cabecera(token(cliente, usuario_con_rol(
        url_admin_bd, e['id'], 'contador'))))
    assert (r.status_code, r.json()['anulada'], r.json()['contable']) == (200, True, '5000.00')
    assert lineas_asiento(url_admin_bd, af.asiento(url_admin_bd, d['id'], 'activo_fijo.depreciacion_anulada')) == [
        ('395141', '5000.00', '0.00', None), ('683141', '0.00', '5000.00', 'PRO')]
    assert ejecutar(url_admin_bd, 'SELECT d.estado, p.anulada FROM documento d JOIN af_depreciacion p ON p.documento_id = d.id WHERE d.id = %s', (d['id'],)) == [
        ('anulado', True)]
    af.activo(cliente, t, codigo='MAQ-009', descripcion='Montacargas Toyota', clase='MAQ', placa=None, adquisicion='2026-02-01', costo='60000', residual='0')
    n = af.depreciar(cliente, t, '2026-02')
    assert (n['registro'], n['contable'], [l['codigo'] for l in n['lineas']]) == ('DAF-3', '5500.00', ['MAQ-009', 'VEH-001'])


def test_solo_la_ultima_409_ya_anulada_409_inexistente_404_motivo_422_consulta_403_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    af.activo(cliente, t)
    a = af.depreciar(cliente, t, '2026-01')
    b = af.depreciar(cliente, t, '2026-02')
    r = cliente.post(f"{URL}/{a['id']}/anulacion", json={'motivo': 'corregir enero'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'ESTADO', 'mensaje': 'solo se anula la última depreciación; la del 2026-01 tiene periodos posteriores'})
    cliente.post(f"{URL}/{b['id']}/anulacion", json={'motivo': 'corregir febrero'}, headers=cabecera(t))
    r = cliente.post(f"{URL}/{b['id']}/anulacion", json={'motivo': 'corregir febrero'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'ESTADO', 'mensaje': 'la depreciación DAF-2 ya está anulada'})
    r = cliente.post(f'{URL}/{uuid.uuid4()}/anulacion', json={'motivo': 'corregir febrero'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'depreciación inexistente'})
    for cuerpo in ({'motivo': 'x'}, {}, {'motivo': 'corregir enero', 'extra': 1}):
        assert cliente.post(f"{URL}/{a['id']}/anulacion", json=cuerpo, headers=cabecera(t)).status_code == 422, cuerpo
    r = cliente.post(f"{URL}/{a['id']}/anulacion", json={'motivo': 'corregir enero'}, headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))))
    assert r.status_code == 403
    assert cliente.post(f"{URL}/{a['id']}/anulacion", json={'motivo': 'corregir enero'}).status_code == 401
    assert ejecutar(url_admin_bd, 'SELECT periodo, anulada FROM af_depreciacion WHERE empresa_id = %s ORDER BY periodo', (e['id'],)) == [
        ('2026-01', False), ('2026-02', True)]
