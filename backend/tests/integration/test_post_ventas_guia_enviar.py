import base64
import hashlib
import io
import json
import uuid
import zipfile
from datetime import datetime
from zoneinfo import ZoneInfo

from tests.integration.utils.cpe import configurar_emisor
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol
from tests.integration.utils.guias import credenciales, guia
from tests.integration.utils.sunat_gre import SunatGre
from tests.integration.utils.ventas import maestros

HOY = datetime.now(ZoneInfo('America/Lima')).date().isoformat()


def test_pide_el_token_envia_el_zip_y_guarda_el_ticket(cliente, url_admin_bd, monkeypatch):
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    configurar_emisor(cliente, t, usuario='MODDATOS', clave='moddatos')
    g = guia(cliente, t, m, HOY)
    s = SunatGre(monkeypatch, {})
    try:
        credenciales(cliente, t, s.url)
        r = cliente.post(f"/api/ventas/guias/{g['id']}/enviar", headers=cabecera(t))
        x = r.json()
        assert (r.status_code, x) == (200, {**g, 'estado': 'enviado', 'ticket': '9a8b7c6d-1111-2222-3333-444455556666', 'intentos': 1, 'enviado_en': x['enviado_en']})
        pedido_token, envio = s.recibido
        assert pedido_token['ruta'] == '/v1/clientessol/e73c9bdb-8a64-4e3e-ab6e-e4f4d71b6570/oauth2/token/'
        assert dict(p.split('=', 1) for p in pedido_token['cuerpo'].decode().split('&')) == {
            'grant_type': 'password', 'scope': 'https%3A%2F%2Fapi-cpe.sunat.gob.pe', 'client_id': 'e73c9bdb-8a64-4e3e-ab6e-e4f4d71b6570',
            'client_secret': 'secreto-de-prueba-123', 'username': f"{e['ruc']}MODDATOS", 'password': 'moddatos'}
        cuerpo = json.loads(envio['cuerpo'])['archivo']
        z = base64.b64decode(cuerpo['arcGreZip'])
        assert (envio['ruta'], envio['cabeceras']['Authorization'], cuerpo['nomArchivo'], cuerpo['hashZip']) == (
            f"/v1/contribuyente/gem/comprobantes/{e['ruc']}-09-T001-1", 'Bearer token-de-prueba.abc.def', f"{e['ruc']}-09-T001-1.zip", hashlib.sha256(z).hexdigest())
        assert zipfile.ZipFile(io.BytesIO(z)).read(f"{e['ruc']}-09-T001-1.xml") == bytes(ejecutar(url_admin_bd, 'SELECT xml FROM venta_guia WHERE id = %s', (g['id'],))[0][0])
        # una guía enviada no se reenvía
        r = cliente.post(f"/api/ventas/guias/{g['id']}/enviar", headers=cabecera(t))
        assert (r.status_code, r.json()) == (409, {'codigo': 'ESTADO', 'mensaje': 'la guía está enviado: consulte su ticket'})
    finally:
        s.cerrar()


def test_sin_credenciales_409_sin_cambiar_la_guia(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    configurar_emisor(cliente, t, usuario='MODDATOS', clave='moddatos')
    g = guia(cliente, t, m, HOY)
    r = cliente.post(f"/api/ventas/guias/{g['id']}/enviar", headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'SIN_PROVEEDOR', 'mensaje': 'registre el usuario y la clave SOL en «Emisión electrónica» y las credenciales de API de SUNAT de la guía'})
    assert ejecutar(url_admin_bd, 'SELECT estado, intentos FROM venta_guia WHERE id = %s', (g['id'],)) == [('firmado', 0)]


def test_servicio_caido_deja_la_guia_en_error_para_reintentar(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = maestros(url_admin_bd, e)
    t = token(cliente, e['admin'])
    configurar_emisor(cliente, t, usuario='MODDATOS', clave='moddatos')
    g = guia(cliente, t, m, HOY)
    credenciales(cliente, t, 'https://127.0.0.1:1')
    r = cliente.post(f"/api/ventas/guias/{g['id']}/enviar", headers=cabecera(t))
    assert (r.status_code, r.json()['estado'], r.json()['intentos'], r.json()['ticket']) == (200, 'error', 1, None)
    assert r.json()['descripcion'].startswith('no se pudo conectar con SUNAT')


def test_inexistente_404_sin_permiso_403_y_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    r = cliente.post(f'/api/ventas/guias/{uuid.uuid4()}/enviar', headers=cabecera(t))
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'guía inexistente'})
    r = cliente.post(f'/api/ventas/guias/{uuid.uuid4()}/enviar', headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))))
    assert (r.status_code, r.json()['codigo']) == (403, 'NX011')
    r = cliente.post(f'/api/ventas/guias/{uuid.uuid4()}/enviar')
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
