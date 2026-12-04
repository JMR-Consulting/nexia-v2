import uuid

from tests.integration.utils import agro
from tests.integration.utils.archivos import texto_pdf
from tests.integration.utils.datos import cabecera, empresa, token, usuario_con_rol


def test_packing_list_pallet_por_pallet(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    m, p = agro.cerrado(cliente, url_admin_bd, e, t)
    a = agro.pallet(cliente, t, p, 'PL-001', 20)
    b = agro.pallet(cliente, t, p, 'PL-002', 10)
    x = cliente.post('/api/agro/despachos', json={**agro.DESPACHO, 'pallets': [a['id'], b['id']]}, headers=cabecera(t)).json()
    r = cliente.get(f"/api/agro/despachos/{x['id']}/packing-list", headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))))
    assert (r.status_code, r.headers['content-type'], r.headers['content-disposition']) == (200, 'application/pdf', 'inline; filename="packing_list_DPA-1.pdf"')
    texto = texto_pdf(r.content)
    esperados = ('Packing list DPA-1', e['razon_social'], 'Contenedor MSKU1234567 · precinto PE-778899 · termógrafo TG-55', 'Destino: Valencia, España · cliente Agrícola Valle Sur S.A.C.',
                 'Certificados: fitosanitario SENASA-2026-1188 · de origen CO-2026-0451', 'PL-001 Caja de 25 kg G EXTRA OPA-1 20 500.000',
                 'PL-002 Caja de 25 kg G EXTRA OPA-1 10 250.000', '2 pallets 30 750.000')
    assert [y for y in esperados if y not in texto] == []


def test_inexistente_404_sin_modulo_403_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    agro.activar(url_admin_bd, e)
    r = cliente.get(f'/api/agro/despachos/{uuid.uuid4()}/packing-list', headers=cabecera(token(cliente, e['admin'])))
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'despacho inexistente'})
    sin = empresa(url_admin_bd)
    r = cliente.get(f'/api/agro/despachos/{uuid.uuid4()}/packing-list', headers=cabecera(token(cliente, sin['admin'])))
    assert (r.status_code, r.json()) == (403, {'codigo': 'MODULO', 'mensaje': 'la empresa no tiene contratado el módulo Agroexportación'})
    assert cliente.get(f'/api/agro/despachos/{uuid.uuid4()}/packing-list').status_code == 401
