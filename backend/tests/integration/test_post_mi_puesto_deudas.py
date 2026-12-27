"""POST /api/mi-puesto/deudas: fió o pagó (cliente), compré fiado o le pagué (proveedor) (D-264)."""
from tests.integration.utils import mi_puesto
from tests.integration.utils.datos import (
    cabecera,
    ejecutar,
    empresa,
    token,
    usuario_con_rol,
)

URL = '/api/mi-puesto/deudas'


def test_fio_y_pago_parcial_sin_asiento(cliente, url_admin_bd):
    e = empresa(url_admin_bd, edicion='enterprise')
    t = token(cliente, e['admin'])
    rosa = mi_puesto.persona(cliente, t, 'Rosa')
    r = cliente.post(URL, headers=cabecera(t), json={'persona_id': rosa, 'fecha': '2026-12-20', 'tipo': 'deuda', 'importe': '30', 'nota': '2 kilos de pollo'})
    assert (r.status_code, {k: v for k, v in r.json().items() if k != 'id'}) == (201, {
        'persona_id': rosa, 'nombre': 'Rosa', 'tipo_persona': 'cliente', 'fecha': '2026-12-20', 'tipo': 'deuda', 'importe': '30.00', 'nota': '2 kilos de pollo',
        'anulado': False, 'motivo_anulacion': None})
    r = cliente.post(URL, headers=cabecera(t), json={'persona_id': rosa, 'fecha': '2026-12-21', 'tipo': 'pago', 'importe': '12.50'})
    assert (r.status_code, r.json()['importe']) == (201, '12.50')
    assert cliente.get('/api/mi-puesto/personas', headers=cabecera(t)).json()[0]['saldo'] == '17.50'
    # el fiado es control del puesto: no genera asiento
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM asiento WHERE empresa_id = %s', (e['id'],)) == [(0,)]


def test_no_se_paga_mas_de_lo_que_se_debe_ni_a_un_desactivado(cliente, url_admin_bd):
    t = token(cliente, empresa(url_admin_bd, edicion='micro')['admin'])
    rosa = mi_puesto.persona(cliente, t, 'Rosa')
    mi_puesto.anotar(cliente, t, rosa, 'deuda', '20')
    r = cliente.post(URL, headers=cabecera(t), json={'persona_id': rosa, 'fecha': '2026-12-20', 'tipo': 'pago', 'importe': '20.01'})
    assert (r.status_code, r.json()) == (409, {'codigo': 'SALDO', 'mensaje': 'el pago supera lo que se debe: S/ 20.00'})
    cliente.put(f'/api/mi-puesto/personas/{rosa}', headers=cabecera(t), json={'nombre': 'Rosa', 'activo': False})
    r = cliente.post(URL, headers=cabecera(t), json={'persona_id': rosa, 'fecha': '2026-12-20', 'tipo': 'deuda', 'importe': '5'})
    assert (r.status_code, r.json()) == (409, {'codigo': 'ESTADO', 'mensaje': 'Rosa está desactivado'})


def test_persona_inexistente_o_de_otra_empresa(cliente, url_admin_bd):
    t = token(cliente, empresa(url_admin_bd, edicion='micro')['admin'])
    rosa = mi_puesto.persona(cliente, t, 'Rosa')
    otra = token(cliente, empresa(url_admin_bd, edicion='micro')['admin'])
    r = cliente.post(URL, headers=cabecera(otra), json={'persona_id': rosa, 'fecha': '2026-12-20', 'tipo': 'deuda', 'importe': '5'})
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'cliente o proveedor inexistente'})


def test_datos_invalidos_responden_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd, edicion='micro')
    t = token(cliente, e['admin'])
    rosa = mi_puesto.persona(cliente, t, 'Rosa')
    base = {'persona_id': rosa, 'fecha': '2026-12-20', 'tipo': 'deuda', 'importe': '5'}
    for cambio, campo in (({'importe': '0'}, 'importe'), ({'importe': '1.001'}, 'importe'), ({'tipo': 'fio'}, 'tipo'), ({'persona_id': 'x'}, 'persona_id'),
                          ({'extra': 1}, 'extra'), ({'nota': ''}, 'nota')):
        r = cliente.post(URL, headers=cabecera(t), json={**base, **cambio})
        assert (r.status_code, r.json()['detalle'][0]['campo']) == (422, campo)
    r = cliente.post(URL, headers=cabecera(t), json={**base, 'fecha': '2999-01-01'})
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'la fecha no puede ser posterior a hoy'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM mpt_deuda WHERE empresa_id = %s', (e['id'],)) == [(0,)]


def test_sin_permiso_sin_modulo_y_sin_token(cliente, url_admin_bd):
    e = empresa(url_admin_bd, edicion='micro')
    rosa = mi_puesto.persona(cliente, token(cliente, e['admin']), 'Rosa')
    cuerpo = {'persona_id': rosa, 'fecha': '2026-12-20', 'tipo': 'deuda', 'importe': '5'}
    r = cliente.post(URL, headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))), json=cuerpo)
    assert (r.status_code, r.json()['codigo']) == (403, 'NX011')
    r = cliente.post(URL, headers=cabecera(token(cliente, empresa(url_admin_bd)['admin'])), json=cuerpo)
    assert (r.status_code, r.json()['codigo']) == (403, 'MODULO')
    assert cliente.post(URL, json=cuerpo).status_code == 401
