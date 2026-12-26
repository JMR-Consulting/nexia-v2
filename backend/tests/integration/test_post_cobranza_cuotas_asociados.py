"""POST /api/cobranza-cuotas/asociados: registra un puesto o un chofer (D-260)."""
from tests.integration.utils import cobranza_cuotas as cbc
from tests.integration.utils.datos import (
    cabecera,
    ejecutar,
    empresa,
    token,
    usuario_con_rol,
)

URL = '/api/cobranza-cuotas/asociados'


def test_crea_con_grupo_y_whatsapp_y_no_repite_codigo(cliente, url_admin_bd):
    e = empresa(url_admin_bd, edicion='micro')
    t = token(cliente, e['admin'])
    g = cliente.post('/api/cobranza-cuotas/grupos', headers=cabecera(t), json={'nombre': 'Paradero A'}).json()['id']
    r = cliente.post(URL, headers=cabecera(t), json={'codigo': '07', 'nombre': ' Chofer siete ', 'grupo_id': g, 'telefono': '51912345678'})
    assert (r.status_code, {k: v for k, v in r.json().items() if k != 'id'}) == (201, {'codigo': '07', 'nombre': 'Chofer siete', 'grupo_id': g, 'grupo': 'Paradero A',
                                                                                   'telefono': '51912345678', 'activo': True})
    r = cliente.post(URL, headers=cabecera(t), json={'codigo': '07', 'nombre': 'Otro'})
    assert (r.status_code, r.json()) == (409, {'codigo': 'DUPLICADO', 'mensaje': 'ya existe el asociado 07'})
    assert ejecutar(url_admin_bd, 'SELECT codigo, nombre FROM cbc_asociado WHERE empresa_id = %s', (e['id'],)) == [('07', 'Chofer siete')]


def test_grupo_de_otra_empresa_404_datos_invalidos_y_permisos(cliente, url_admin_bd):
    ajenos = cbc.junta(cliente, token(cliente, empresa(url_admin_bd, edicion='micro')['admin']))
    e = empresa(url_admin_bd, edicion='micro')
    t = token(cliente, e['admin'])
    r = cliente.post(URL, headers=cabecera(t), json={'codigo': '01', 'nombre': 'Puesto', 'grupo_id': ajenos['pabellon_a']})
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'grupo inexistente'})
    base = {'codigo': '01', 'nombre': 'Puesto'}
    for cambio in ({'codigo': ''}, {'codigo': 'x' * 21}, {'nombre': 'P'}, {'telefono': '+51 987'}, {'telefono': '0987654321'}, {'grupo_id': '1'}, {'extra': 1}):
        assert cliente.post(URL, headers=cabecera(t), json={**base, **cambio}).status_code == 422, cambio
    r = cliente.post(URL, headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))), json=base)
    assert (r.status_code, r.json()['codigo']) == (403, 'NX011')
    assert cliente.post(URL, json=base).status_code == 401
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM cbc_asociado WHERE empresa_id = %s', (e['id'],)) == [(0,)]
