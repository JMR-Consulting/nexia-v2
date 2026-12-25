import uuid
from datetime import datetime
from zoneinfo import ZoneInfo

from tests.integration.utils.cpe import configurar_emisor
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol
from tests.integration.utils.guias import credenciales, destinatario, guia, guia_transportista
from tests.integration.utils.sunat_gre import SunatGre, cdr
from tests.integration.utils.ventas import maestros

HOY = datetime.now(ZoneInfo('America/Lima')).date().isoformat()


def _enviada(cliente, url_admin_bd, s):
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    configurar_emisor(cliente, t, usuario='MODDATOS', clave='moddatos')
    g = guia(cliente, t, m, HOY)
    credenciales(cliente, t, s.url)
    r = cliente.post(f"/api/ventas/guias/{g['id']}/enviar", headers=cabecera(t))
    assert r.json()['estado'] == 'enviado', r.json()['descripcion']
    return e, t, g


def test_aceptada_guarda_la_cdr_y_contabilidad_registra_la_guia(cliente, url_admin_bd, monkeypatch):
    s = SunatGre(monkeypatch, {'codRespuesta': '0', 'arcCdr': cdr(), 'indCdrGenerado': '1'})
    try:
        e, t, g = _enviada(cliente, url_admin_bd, s)
        r = cliente.post(f"/api/ventas/guias/{g['id']}/consultar", headers=cabecera(t))
        x = r.json()
        assert (r.status_code, x) == (200, {**g, 'estado': 'aceptado', 'ticket': '9a8b7c6d-1111-2222-3333-444455556666', 'codigo': '0',
                                            'descripcion': 'La Guia numero T001-1, ha sido aceptada', 'intentos': 1, 'enviado_en': x['enviado_en'], 'consultado_en': x['consultado_en']})
        assert s.recibido[-1]['ruta'] == '/v1/contribuyente/gem/comprobantes/envios/9a8b7c6d-1111-2222-3333-444455556666'
        assert ejecutar(url_admin_bd, 'SELECT guia, fecha::text, motivo, destinatario, nombre FROM ctb_guia WHERE empresa_id = %s', (e['id'],)) == [
            ('T001-1', HOY, '01', '20131312955', 'Cliente S.A.C.')]
        assert ejecutar(url_admin_bd, "SELECT td.codigo FROM venta_guia g JOIN documento d ON d.id = g.documento_id JOIN tipo_documento td ON td.id = d.tipo_documento_id WHERE g.id = %s", (g['id'],)) == [('GRR',)]
        r = cliente.post(f"/api/ventas/guias/{g['id']}/consultar", headers=cabecera(t))
        assert (r.status_code, r.json()) == (409, {'codigo': 'ESTADO', 'mensaje': 'la guía está aceptado: solo se consulta la que está enviada'})
    finally:
        s.cerrar()


def test_en_proceso_queda_enviada_y_rechazada_no_llega_a_contabilidad(cliente, url_admin_bd, monkeypatch):
    s = SunatGre(monkeypatch, {'codRespuesta': '98'})
    try:
        e, t, g = _enviada(cliente, url_admin_bd, s)
        r = cliente.post(f"/api/ventas/guias/{g['id']}/consultar", headers=cabecera(t))
        assert (r.status_code, r.json()['estado']) == (200, 'enviado')
        s.respuesta_estado = {'codRespuesta': '99', 'error': {'numError': '2563', 'desError': 'El peso bruto total debe ser mayor a cero'}, 'indCdrGenerado': '0'}
        r = cliente.post(f"/api/ventas/guias/{g['id']}/consultar", headers=cabecera(t))
        assert (r.status_code, r.json()['estado'], r.json()['codigo'], r.json()['descripcion']) == (200, 'rechazado', '2563', 'El peso bruto total debe ser mayor a cero')
        assert ejecutar(url_admin_bd, 'SELECT count(*) FROM ctb_guia WHERE empresa_id = %s', (e['id'],)) == [(0,)]
    finally:
        s.cerrar()


def test_guia_del_transportista_aceptada_no_pasa_al_cruce_de_contabilidad(cliente, url_admin_bd, monkeypatch):
    s = SunatGre(monkeypatch, {'codRespuesta': '0', 'arcCdr': cdr(descripcion='La Guia numero V001-1, ha sido aceptada'), 'indCdrGenerado': '1'})
    try:
        e = empresa(url_admin_bd)
        m = maestros(url_admin_bd, e)
        t = token(cliente, e['admin'])
        configurar_emisor(cliente, t, usuario='MODDATOS', clave='moddatos')
        g = guia_transportista(cliente, t, m, destinatario(url_admin_bd, e), HOY)
        credenciales(cliente, t, s.url)
        r = cliente.post(f"/api/ventas/guias/{g['id']}/enviar", headers=cabecera(t))
        assert (r.status_code, r.json()['estado']) == (200, 'enviado')
        assert s.recibido[-1]['ruta'] == f"/v1/contribuyente/gem/comprobantes/{e['ruc']}-31-V001-1"
        r = cliente.post(f"/api/ventas/guias/{g['id']}/consultar", headers=cabecera(t))
        assert (r.status_code, r.json()['estado'], r.json()['descripcion']) == (200, 'aceptado', 'La Guia numero V001-1, ha sido aceptada')
        assert ejecutar(url_admin_bd, 'SELECT count(*) FROM ctb_guia WHERE empresa_id = %s', (e['id'],)) == [(0,)]
        assert ejecutar(url_admin_bd, 'SELECT documento_id FROM venta_guia WHERE id = %s', (g['id'],)) == [(None,)]
    finally:
        s.cerrar()


def test_guia_no_enviada_409_inexistente_404_sin_permiso_403_y_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    configurar_emisor(cliente, t)
    g = guia(cliente, t, m, HOY)
    r = cliente.post(f"/api/ventas/guias/{g['id']}/consultar", headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'ESTADO', 'mensaje': 'la guía está firmado: solo se consulta la que está enviada'})
    r = cliente.post(f'/api/ventas/guias/{uuid.uuid4()}/consultar', headers=cabecera(t))
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'guía inexistente'})
    r = cliente.post(f"/api/ventas/guias/{g['id']}/consultar", headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))))
    assert (r.status_code, r.json()['codigo']) == (403, 'NX011')
    r = cliente.post(f"/api/ventas/guias/{g['id']}/consultar")
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
