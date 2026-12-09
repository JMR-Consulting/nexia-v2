import os

from tests.integration.utils.cpe import certificado
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol

LLAVE = os.environ['NEXIA_CLAVE_CIFRADO']


def test_guarda_el_emisor_con_el_certificado_y_la_clave_cifrados(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    c = certificado('JMR CONSULTING')
    r = cliente.put('/api/ventas/cpe/emisor', headers=cabecera(t), json={'establecimiento': '0001', 'nombre_comercial': 'JMR', 'cuenta_detracciones': '00-051-123456',
                    'url': 'https://e-beta.sunat.gob.pe/ol-ti-itcpfegem-beta/billService', 'usuario': 'moddatos', 'clave': 'moddatos',
                    'certificado_pfx': c['pfx'], 'certificado_clave': c['clave']})
    b = r.json()
    assert r.status_code == 200
    assert b == {'configurado': True, 'establecimiento': '0001', 'nombre_comercial': 'JMR', 'cuenta_detracciones': '00-051-123456',
                 'url': 'https://e-beta.sunat.gob.pe/ol-ti-itcpfegem-beta/billService', 'usuario': 'MODDATOS', 'certificado_titular': 'CN=JMR CONSULTING',
                 'certificado_vence': c['vence'], 'actualizado_en': b['actualizado_en']}
    fila = ejecutar(url_admin_bd, """SELECT position('BEGIN' in encode(certificado, 'escape')), pgp_sym_decrypt(clave, %s), pgp_sym_decrypt(certificado, %s)
                                     FROM venta_cpe_emisor WHERE empresa_id = %s""", (LLAVE, LLAVE, e['id']))[0]
    assert fila[0] == 0
    assert fila[1] == 'moddatos'
    assert fila[2].startswith('-----BEGIN PRIVATE KEY-----') and fila[2].endswith(c['pem'])


def test_sin_secretos_conserva_el_certificado_y_la_clave_anteriores(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    c = certificado()
    cliente.put('/api/ventas/cpe/emisor', headers=cabecera(t), json={'usuario': 'USU01', 'clave': 'clave-ose', 'certificado_pfx': c['pfx'], 'certificado_clave': c['clave']})
    antes = ejecutar(url_admin_bd, 'SELECT clave, certificado FROM venta_cpe_emisor WHERE empresa_id = %s', (e['id'],))
    r = cliente.put('/api/ventas/cpe/emisor', headers=cabecera(t), json={'usuario': 'USU01', 'nombre_comercial': 'Nuevo nombre'})
    assert (r.status_code, r.json()['nombre_comercial'], r.json()['certificado_titular']) == (200, 'Nuevo nombre', 'CN=EMPRESA DE PRUEBA')
    assert ejecutar(url_admin_bd, 'SELECT clave, certificado FROM venta_cpe_emisor WHERE empresa_id = %s', (e['id'],)) == antes


def test_clave_del_certificado_equivocada_responde_422_y_no_guarda(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    c = certificado()
    r = cliente.put('/api/ventas/cpe/emisor', headers=cabecera(token(cliente, e['admin'])), json={'certificado_pfx': c['pfx'], 'certificado_clave': 'otra'})
    assert (r.status_code, r.json()) == (422, {'codigo': 'CERTIFICADO', 'mensaje': 'el certificado no se abre con esa clave o no es un archivo .pfx/.p12'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM venta_cpe_emisor WHERE empresa_id = %s', (e['id'],)) == [(0,)]


def test_certificado_que_no_es_base64_responde_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.put('/api/ventas/cpe/emisor', headers=cabecera(token(cliente, e['admin'])), json={'certificado_pfx': 'esto no es base64 ###', 'certificado_clave': 'x'})
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'el certificado debe venir en base64'})


def test_certificado_sin_su_clave_responde_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = cliente.put('/api/ventas/cpe/emisor', headers=cabecera(token(cliente, e['admin'])), json={'certificado_pfx': certificado()['pfx']})
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'datos inválidos', 'detalle': [{'campo': '', 'error': 'Value error, el certificado .pfx va con su clave'}]})


def test_direccion_sin_https_y_propiedad_extra_responden_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    r = cliente.put('/api/ventas/cpe/emisor', headers=cabecera(t), json={'url': 'http://ose.ejemplo.pe/billService'})
    assert (r.status_code, r.json()['detalle'][0]['campo']) == (422, 'url')
    r = cliente.put('/api/ventas/cpe/emisor', headers=cabecera(t), json={'ruc': '20100066603'})
    assert (r.status_code, r.json()['detalle']) == (422, [{'campo': 'ruc', 'error': 'Extra inputs are not permitted'}])
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM venta_cpe_emisor WHERE empresa_id = %s', (e['id'],)) == [(0,)]


def test_texto_con_codigo_se_guarda_literal(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    nombre = "<script>alert(1)</script>'; DROP TABLE venta_cpe; --"
    r = cliente.put('/api/ventas/cpe/emisor', headers=cabecera(token(cliente, e['admin'])), json={'nombre_comercial': nombre})
    assert (r.status_code, r.json()['nombre_comercial']) == (200, nombre)
    assert ejecutar(url_admin_bd, "SELECT to_regclass('venta_cpe')::text, nombre_comercial FROM venta_cpe_emisor WHERE empresa_id = %s", (e['id'],)) == [('venta_cpe', nombre)]


def test_contador_sin_permiso_sensible_responde_403(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'contador'))
    r = cliente.put('/api/ventas/cpe/emisor', headers=cabecera(t), json={'nombre_comercial': 'X'})
    assert (r.status_code, r.json()) == (403, {'codigo': 'NX011', 'mensaje': 'se requiere el permiso ventas.cpe.administrar (367)'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM venta_cpe_emisor WHERE empresa_id = %s', (e['id'],)) == [(0,)]


def test_cada_empresa_guarda_su_propio_emisor(cliente, url_admin_bd):
    a = empresa(url_admin_bd)
    b = empresa(url_admin_bd)
    cliente.put('/api/ventas/cpe/emisor', headers=cabecera(token(cliente, a['admin'])), json={'nombre_comercial': 'A'})
    cliente.put('/api/ventas/cpe/emisor', headers=cabecera(token(cliente, b['admin'])), json={'nombre_comercial': 'B'})
    assert ejecutar(url_admin_bd, 'SELECT empresa_id::text, nombre_comercial FROM venta_cpe_emisor WHERE empresa_id IN (%s, %s) ORDER BY 2',
                    (a['id'], b['id'])) == [(a['id'], 'A'), (b['id'], 'B')]


def test_sin_token_y_token_invalido_responden_401(cliente):
    r = cliente.put('/api/ventas/cpe/emisor', json={})
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
    r = cliente.put('/api/ventas/cpe/emisor', headers=cabecera('token-inventado'), json={})
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'token de sesión inválido'})
