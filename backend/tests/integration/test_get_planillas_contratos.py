from tests.integration.utils import planillas
from tests.integration.utils.datos import cabecera, empresa, token, usuario_con_rol


def test_lista_los_contratos_de_la_empresa(cliente, url_admin_bd):
    e, otra = empresa(url_admin_bd), empresa(url_admin_bd)
    planillas.activar(url_admin_bd, e)
    planillas.activar(url_admin_bd, otra)
    k = planillas.contrato(url_admin_bd, e, '41234567', 'Ana Torres', '3000.00', pension='AFP', afp='PRIMA', comision='flujo')
    planillas.contrato(url_admin_bd, otra, '49999999', 'Otro')
    # D-229: el rol de consulta ya no ve remuneraciones; las ve quien tiene permiso de consulta de planillas (rol contador)
    r = cliente.get('/api/planillas/contratos', headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))))
    assert (r.status_code, r.json()) == (403, {'codigo': 'NX011', 'mensaje': 'se requiere el permiso planillas.planilla.consultar (367)'})
    r = cliente.get('/api/planillas/contratos', headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'contador'))))
    assert (r.status_code, [{x: c[x] for x in ('id', 'nombre', 'regimen', 'centro_costo', 'remuneracion', 'pension', 'afp', 'comision', 'ingreso', 'cese')} for c in r.json()]) == (
        200, [{'id': k, 'nombre': 'Ana Torres', 'regimen': 'general', 'centro_costo': 'ADM', 'remuneracion': '3000.00', 'pension': 'AFP', 'afp': 'PRIMA', 'comision': 'flujo',
               'ingreso': '2025-01-01', 'cese': None}])


def test_sin_token_responde_401(cliente):
    r = cliente.get('/api/planillas/contratos')
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
