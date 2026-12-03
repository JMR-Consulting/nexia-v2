import uuid

from tests.integration.utils import agro
from tests.integration.utils.datos import cabecera, empresa, token, usuario_con_rol


def test_la_liquidacion_con_sus_lineas(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    m = agro.preparar_liquidacion(url_admin_bd, cliente, e, t)
    rec = agro.aceptada(cliente, t, m)
    x = cliente.post('/api/agro/liquidaciones', json={'fecha': '2026-12-03', 'productor_documento': '41234567', 'comprobante': '04', 'serie': 'E001', 'numero': '7',
                     'afectacion': 'gravado', 'recepciones': [rec['id']]}, headers=cabecera(t)).json()
    r = cliente.get(f"/api/agro/liquidaciones/{x['id']}", headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))))
    assert (r.status_code, r.json()) == (200, {k: v for k, v in x.items() if k != 'asiento_id'})


def test_de_otra_empresa_404_uuid_invalido_422_sin_token_401(cliente, url_admin_bd):
    e, otra = empresa(url_admin_bd), empresa(url_admin_bd)
    agro.preparar(url_admin_bd, e)
    t2 = token(cliente, otra['admin'])
    m2 = agro.preparar_liquidacion(url_admin_bd, cliente, otra, t2)
    rec = agro.aceptada(cliente, t2, m2)
    x = cliente.post('/api/agro/liquidaciones', json={'fecha': '2026-12-03', 'productor_documento': '41234567', 'comprobante': '04', 'serie': 'E001', 'numero': '7',
                     'afectacion': 'exonerado', 'recepciones': [rec['id']]}, headers=cabecera(t2)).json()
    t = token(cliente, e['admin'])
    for i in (x['id'], str(uuid.uuid4())):
        r = cliente.get(f'/api/agro/liquidaciones/{i}', headers=cabecera(t))
        assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'liquidación inexistente'})
    assert cliente.get('/api/agro/liquidaciones/1', headers=cabecera(t)).status_code == 422
    assert cliente.get(f"/api/agro/liquidaciones/{x['id']}").status_code == 401
