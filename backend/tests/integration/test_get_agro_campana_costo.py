import uuid

from tests.integration.utils import agro
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token


def test_la_campana_nace_con_su_objeto_de_costo(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    m = agro.preparar(url_admin_bd, e)
    m.update(agro.campana(cliente, t, m))
    r = cliente.get(f"/api/agro/campanas/{m['campana']}/costo", headers=cabecera(t))
    o = ejecutar(url_admin_bd, """SELECT o.id::text, t.codigo, o.estado FROM agr_campana c JOIN objeto_costo o ON o.id = c.objeto_costo_id
                                  JOIN tipo_objeto_costo t ON t.id = o.tipo_id WHERE c.id = %s""", (m['campana'],))
    assert o == [(r.json()['objeto_id'], 'campana_agro', 'abierto')]
    assert (r.status_code, r.json()) == (200, {'id': m['campana'], 'codigo': '2026', 'estado': 'abierta', 'siembra': '2026-04-01', 'fundo': 'F-01', 'tenencia': 'alquilado',
                                               'lote_campo': 'L-01', 'hectareas': '10.00', 'cultivo': 'anual', 'clase': 'transitorio', 'item_id': m['paprika'], 'producto': 'PAP-SEC', 'objeto_id': o[0][0],
                                               'objeto': 'F-01-L-01-2026', 'cosechas': [], 'kilos': '0.000', 'valor': '0.00', 'cierre': None})


def test_campana_anterior_sin_objeto_lo_recibe_al_consultarla(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    m = agro.preparar(url_admin_bd, e)
    m.update(agro.campana(cliente, t, m))
    ejecutar(url_admin_bd, 'UPDATE agr_campana SET objeto_costo_id = NULL WHERE id = %s RETURNING id', (m['campana'],))
    r = cliente.get(f"/api/agro/campanas/{m['campana']}/costo", headers=cabecera(t))
    assert (r.status_code, r.json()['objeto']) == (200, 'F-01-L-01-2026')
    assert ejecutar(url_admin_bd, 'SELECT objeto_costo_id::text FROM agr_campana WHERE id = %s', (m['campana'],)) == [(r.json()['objeto_id'],)]


def test_campana_inexistente_o_de_otra_empresa_404(cliente, url_admin_bd):
    e, otra = empresa(url_admin_bd), empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    m = agro.preparar(url_admin_bd, e)
    m.update(agro.campana(cliente, t, m))
    agro.activar(url_admin_bd, otra)
    for i, tk in ((m['campana'], token(cliente, otra['admin'])), (str(uuid.uuid4()), t)):
        r = cliente.get(f'/api/agro/campanas/{i}/costo', headers=cabecera(tk))
        assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'campaña inexistente'})


def test_sin_modulo_403_id_invalido_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    r = cliente.get(f'/api/agro/campanas/{uuid.uuid4()}/costo', headers=cabecera(t))
    assert (r.status_code, r.json()) == (403, {'codigo': 'MODULO', 'mensaje': 'la empresa no tiene contratado el módulo Agroexportación'})
    r = cliente.get("/api/agro/campanas/1'OR'1/costo", headers=cabecera(t))
    assert [x['campo'] for x in r.json()['detalle']] == ['campana_id']


def test_sin_token_responde_401(cliente):
    r = cliente.get(f'/api/agro/campanas/{uuid.uuid4()}/costo')
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
