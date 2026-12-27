"""GET /api/mi-puesto/deudas: fiado, compras fiadas y pagos, del más reciente al más antiguo (D-264)."""
from tests.integration.utils import mi_puesto
from tests.integration.utils.datos import cabecera, empresa, token

URL = '/api/mi-puesto/deudas'


def test_movimientos_de_todos_y_de_una_persona(cliente, url_admin_bd):
    t = token(cliente, empresa(url_admin_bd, edicion='micro')['admin'])
    rosa = mi_puesto.persona(cliente, t, 'Rosa')
    avicola = mi_puesto.persona(cliente, t, 'Avícola Norte', tipo='proveedor')
    a = mi_puesto.anotar(cliente, t, rosa, 'deuda', '30', '2026-12-18')
    b = mi_puesto.anotar(cliente, t, avicola, 'deuda', '400', '2026-12-19')
    c = mi_puesto.anotar(cliente, t, rosa, 'pago', '10', '2026-12-20')
    r = cliente.get(URL, headers=cabecera(t))
    assert (r.status_code, r.json()) == (200, [c, b, a])
    assert c == {'id': c['id'], 'persona_id': rosa, 'nombre': 'Rosa', 'tipo_persona': 'cliente', 'fecha': '2026-12-20', 'tipo': 'pago', 'importe': '10.00',
                 'nota': None, 'anulado': False, 'motivo_anulacion': None}
    r = cliente.get(URL, headers=cabecera(t), params={'persona_id': avicola})
    assert (r.status_code, r.json()) == (200, [b])


def test_otra_empresa_no_ve_los_movimientos_y_uuid_invalido(cliente, url_admin_bd):
    t = token(cliente, empresa(url_admin_bd, edicion='micro')['admin'])
    mi_puesto.anotar(cliente, t, mi_puesto.persona(cliente, t, 'Rosa'), 'deuda', '5')
    otra = token(cliente, empresa(url_admin_bd, edicion='micro')['admin'])
    assert cliente.get(URL, headers=cabecera(otra)).json() == []
    assert cliente.get(URL, headers=cabecera(t), params={'persona_id': 'x'}).status_code == 422


def test_sin_modulo_y_sin_token(cliente, url_admin_bd):
    r = cliente.get(URL, headers=cabecera(token(cliente, empresa(url_admin_bd)['admin'])))
    assert (r.status_code, r.json()['codigo']) == (403, 'MODULO')
    assert cliente.get(URL).status_code == 401
