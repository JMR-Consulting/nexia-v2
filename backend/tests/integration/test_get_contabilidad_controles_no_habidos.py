import random

from tests.integration.utils.compras import maestros
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token

URL = '/api/contabilidad/controles/no-habidos'


def test_lista_las_compras_de_proveedores_no_habidos_o_no_activos(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    ruc = '20' + ''.join(random.choices('0123456789', k=9))
    m = maestros(url_admin_bd, e, ruc=ruc)
    assert cliente.post('/api/compras', headers=cabecera(t), json={'tipo': '01', 'proveedor_id': m['proveedor'], 'serie': 'F001', 'numero': '5', 'fecha_emision': '2026-11-10',
                        'lineas': [{'item_id': m['servicio'], 'cantidad': '1', 'base': '1000.00', 'centro_costo': 'ADM'}]}).status_code == 201
    ejecutar(url_admin_bd, "INSERT INTO padron_sunat (ruc, razon_social, estado, condicion) VALUES (%s, 'PROVEEDOR S.A.C.', 'ACTIVO', 'HABIDO') RETURNING ruc", (ruc,))
    ejecutar(url_admin_bd, "INSERT INTO padron_sunat_carga (registros, origen) VALUES (1, 'padron_reducido_ruc.zip') RETURNING id")
    r = cliente.get(URL, params={'periodo': '2026-11'}, headers=cabecera(t))
    assert (r.status_code, r.json()['comprobantes']) == (200, [])
    ejecutar(url_admin_bd, "UPDATE padron_sunat SET condicion = 'NO HABIDO' WHERE ruc = %s RETURNING ruc", (ruc,))
    r = cliente.get(URL, params={'periodo': '2026-11'}, headers=cabecera(t))
    x = r.json()
    assert (r.status_code, x['periodo'], [{k: v for k, v in c.items() if k != 'id'} for c in x['comprobantes']]) == (200, '2026-11', [
        {'tipo': '01', 'comprobante': 'F001-5', 'ruc': ruc, 'proveedor': 'Proveedor S.A.C.', 'fecha': '2026-11-10', 'moneda': 'PEN', 'total': '1180.00', 'estado': 'ACTIVO',
         'condicion': 'NO HABIDO'}])
    assert cliente.get(URL, params={'periodo': '2026-10'}, headers=cabecera(t)).json()['comprobantes'] == []


def test_periodo_obligatorio_y_valido_422_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    assert cliente.get(URL, headers=cabecera(t)).status_code == 422
    assert cliente.get(URL, params={'periodo': '2026-13'}, headers=cabecera(t)).status_code == 422
    assert cliente.get(URL, params={'periodo': '2026-11'}).status_code == 401
