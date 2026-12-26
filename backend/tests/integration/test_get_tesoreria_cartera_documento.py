import uuid

from tests.integration.utils import tesoreria
from tests.integration.utils.datos import cabecera, empresa, token
from tests.integration.utils.ventas import maestros


def test_muestra_el_comprobante_con_sus_cobros(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    f = cliente.post('/api/ventas', headers=cabecera(t), json={'tipo': '01', 'cliente_id': m['cliente'], 'serie': 'F001', 'numero': '45', 'fecha_emision': '2026-11-10',
                     'lineas': [{'item_id': m['servicio'], 'cantidad': '1', 'base': '1000.00'}]}).json()
    c = cliente.post('/api/tesoreria/cobros', headers=cabecera(t), json={'cuenta_id': tesoreria.cuenta(url_admin_bd, e), 'documento_id': f['id'], 'fecha': '2026-11-20',
                     'importe': '500.00', 'operacion': '1234'}).json()
    r = cliente.get(f"/api/tesoreria/cartera/{f['id']}", headers=cabecera(t))
    assert (r.status_code, r.json()['saldo'], r.json()['movimientos']) == (200, '680.00', [{'id': c['id'], 'registro': 'COB-1', 'tipo': 'cobro', 'concepto': 'cancelacion',
        'cuenta': 'BCP', 'fecha': '2026-11-20', 'comprobante': 'F001-45', 'tercero': 'Cliente S.A.C.', 'moneda': 'PEN', 'importe': '500.00', 'detraccion': None,
        'retencion': None, 'percepcion': None, 'tipo_cambio': None, 'operacion': '1234'}])


def test_comprobante_de_otra_empresa_responde_404(cliente, url_admin_bd):
    e, otra = empresa(url_admin_bd), empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    f = cliente.post('/api/ventas', headers=cabecera(token(cliente, e['admin'])), json={'tipo': '01', 'cliente_id': m['cliente'], 'serie': 'F001', 'numero': '45',
                     'fecha_emision': '2026-11-10', 'lineas': [{'item_id': m['servicio'], 'cantidad': '1', 'base': '1000.00'}]}).json()
    r = cliente.get(f"/api/tesoreria/cartera/{f['id']}", headers=cabecera(token(cliente, otra['admin'])))
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'comprobante inexistente en la cartera'})


def test_sin_token_responde_401(cliente):
    r = cliente.get(f'/api/tesoreria/cartera/{uuid.uuid4()}')
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
