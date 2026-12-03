import uuid

from tests.integration.utils import agro
from tests.integration.utils.datos import cabecera, empresa, token, usuario_con_rol


def test_la_recepcion_sin_calidad_y_con_ella(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = agro.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    agro.ficha(cliente, t, m)
    rec = agro.recepcion(cliente, t, m)
    url = f"/api/agro/recepciones/{rec['id']}"
    c = token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))
    r = cliente.get(url, headers=cabecera(c))
    assert (r.status_code, r.json()) == (200, {**rec, 'calidad': None})
    q = cliente.put(f'{url}/calidad', json={'fecha': '2026-12-02', 'muestra': '5', 'dictamen': 'aceptado', 'clases': [{'calibre': 'G', 'categoria': 'EXTRA', 'porcentaje': '100'}]},
                    headers=cabecera(t)).json()
    r = cliente.get(url, headers=cabecera(c))
    assert (r.status_code, r.json()) == (200, q)


def test_de_otra_empresa_404_uuid_invalido_422_sin_token_401(cliente, url_admin_bd):
    e, otra = empresa(url_admin_bd), empresa(url_admin_bd)
    agro.preparar(url_admin_bd, e)
    m2 = agro.preparar(url_admin_bd, otra)
    rec = agro.recepcion(cliente, token(cliente, otra['admin']), m2)
    t = token(cliente, e['admin'])
    for i in (rec['id'], str(uuid.uuid4())):
        r = cliente.get(f'/api/agro/recepciones/{i}', headers=cabecera(t))
        assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'recepción inexistente'})
    assert cliente.get('/api/agro/recepciones/1', headers=cabecera(t)).status_code == 422
    assert cliente.get(f"/api/agro/recepciones/{rec['id']}").status_code == 401
