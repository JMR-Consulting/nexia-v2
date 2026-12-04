import uuid

from tests.integration.utils import agro
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol


def test_despacha_el_contenedor_con_sus_pallets_y_packing_list(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    m, p = agro.cerrado(cliente, url_admin_bd, e, t)
    a = agro.pallet(cliente, t, p, 'PL-001', 20)
    b = agro.pallet(cliente, t, p, 'PL-002', 10)
    r = cliente.post('/api/agro/despachos', json={**agro.DESPACHO, 'observacion': 'Frío a 4 °C <ok>', 'pallets': [a['id'], b['id']]}, headers=cabecera(t))
    x = r.json()
    linea = lambda pallet, cajas, kilos: {'pallet': pallet, 'presentacion': 'CJ-25', 'presentacion_nombre': 'Caja de 25 kg', 'calibre': 'G', 'categoria': 'EXTRA', 'cajas': cajas,
                                          'kilos': kilos, 'proceso': 'OPA-1'}
    assert (r.status_code, x) == (201, {'id': x['id'], 'registro': 'DPA-1', 'fecha': '2026-12-08', 'contenedor': 'MSKU1234567', 'precinto': 'PE-778899', 'termografo': 'TG-55',
                                        'certificado_fitosanitario': 'SENASA-2026-1188', 'certificado_origen': 'CO-2026-0451', 'cliente_documento': '20512345671',
                                        'cliente': 'Agrícola Valle Sur S.A.C.', 'puerto_destino': 'Valencia, España', 'observacion': 'Frío a 4 °C <ok>', 'pallets': 2,
                                        'packing': [linea('PL-001', 20, '500.000'), linea('PL-002', 10, '250.000')]})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM agr_despacho_pallet WHERE empresa_id = %s', (e['id'],)) == [(2,)]
    r = cliente.post('/api/agro/despachos', json={**agro.DESPACHO, 'pallets': [b['id']]}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'DUPLICADO', 'mensaje': 'ya se despachó el pallet PL-002 (DPA-1)'})


def test_pallet_inexistente_404_anterior_al_armado_422_cliente_no_registrado_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    m, p = agro.cerrado(cliente, url_admin_bd, e, t)
    a = agro.pallet(cliente, t, p)
    falso = str(uuid.uuid4())
    for cambio, codigo, mensaje in (({'pallets': [falso]}, 404, f'pallet inexistente: {falso}'),
                                    ({'pallets': [a['id']], 'fecha': '2026-12-06'}, 422, 'el despacho no puede ser anterior al armado del pallet PL-001'),
                                    ({'pallets': [a['id']], 'cliente_documento': '20999999991'}, 422, 'el cliente con documento 20999999991 no está registrado en Terceros')):
        r = cliente.post('/api/agro/despachos', json={**agro.DESPACHO, **cambio}, headers=cabecera(t))
        assert (r.status_code, r.json()['mensaje']) == (codigo, mensaje)
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM agr_despacho WHERE empresa_id = %s', (e['id'],)) == [(0,)]


def test_datos_invalidos_422_consulta_403_sin_modulo_403_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    agro.preparar(url_admin_bd, e)
    base = {**agro.DESPACHO, 'pallets': [str(uuid.uuid4())]}
    for cambio in ({'contenedor': 'MSKU123456'}, {'contenedor': '1234MSKU567'}, {'precinto': 'x'}, {'pallets': []}, {'pallets': ['PL-001']}, {'cliente_documento': '123'},
                   {'puerto_destino': 'V'}, {'x': 1}):
        assert (cliente.post('/api/agro/despachos', json={**base, **cambio}, headers=cabecera(t)).status_code, cambio) == (422, cambio)
    assert cliente.post('/api/agro/despachos', json={**base, 'pallets': base['pallets'] * 2}, headers=cabecera(t)).status_code == 422
    assert cliente.post('/api/agro/despachos', json=base, headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta')))).status_code == 403
    sin = empresa(url_admin_bd)
    r = cliente.post('/api/agro/despachos', json=base, headers=cabecera(token(cliente, sin['admin'])))
    assert (r.status_code, r.json()) == (403, {'codigo': 'MODULO', 'mensaje': 'la empresa no tiene contratado el módulo Agroexportación'})
    assert cliente.post('/api/agro/despachos', json=base).status_code == 401
