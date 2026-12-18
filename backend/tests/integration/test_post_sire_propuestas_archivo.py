from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol
from tests.integration.utils.sire import rce

FILA = ('202611', '10/11/2026', '01', 'F001', '00000123', '20131312955', 'PROVEEDOR S.A.C.', '1000.00', '180.00', '0.00', '1180.00', 'PEN', '')


def _subir(cliente, t, contenido, periodo='2026-11', libro='compras'):
    return cliente.post('/api/sire/propuestas/archivo', headers=cabecera(t), data={'libro': libro, 'periodo': periodo},
                        files={'archivo': ('propuesta.txt', contenido, 'text/plain')})


def test_carga_la_propuesta_sin_duplicar_y_actualiza_importes(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    r = _subir(cliente, t, rce(e['ruc'], [FILA, ('202611', '11/11/2026', '03', 'B001', '5', '10000000006', 'PEREZ', '0', '0', '50.00', '50.00', 'PEN', '')]))
    assert (r.status_code, r.json()) == (200, {'libro': 'compras', 'leidos': 2, 'nuevos': 2, 'origen': 'archivo propuesta.txt'})
    r = _subir(cliente, t, rce(e['ruc'], [FILA[:7] + ('1100.00', '198.00', '0.00', '1298.00', 'PEN', '')]))
    assert (r.status_code, r.json()['nuevos']) == (200, 0)
    assert ejecutar(url_admin_bd, "SELECT serie, numero, total::text FROM sire_comprobante WHERE empresa_id = %s ORDER BY serie", (e['id'],)) == [
        ('B001', '5', '50.00'), ('F001', '123', '1298.00')]


def test_archivo_de_otro_periodo_no_se_carga(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = _subir(cliente, token(cliente, e['admin']), rce(e['ruc'], [FILA]), periodo='2026-10')
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'el archivo trae comprobantes de otro periodo que 2026-10'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM sire_comprobante WHERE empresa_id = %s', (e['id'],)) == [(0,)]


def test_archivo_sin_el_formato_responde_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = _subir(cliente, token(cliente, e['admin']), b'<script>alert(1)</script>|x\n1|2\n')
    assert r.status_code == 422
    assert r.json()['mensaje'].startswith('el archivo no tiene el formato de la propuesta RCE; faltan: periodo')


def test_sin_permiso_sire_no_carga(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    r = _subir(cliente, token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'contador')), rce(e['ruc'], [FILA]))
    assert (r.status_code, r.json()) == (403, {'codigo': 'NX011', 'mensaje': 'se requiere el permiso nucleo.sire.administrar (367)'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM sire_comprobante WHERE empresa_id = %s', (e['id'],)) == [(0,)]


def test_cada_empresa_carga_lo_suyo(cliente, url_admin_bd):
    a = empresa(url_admin_bd)
    b = empresa(url_admin_bd)
    _subir(cliente, token(cliente, a['admin']), rce(a['ruc'], [FILA]))
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM sire_comprobante WHERE empresa_id = %s', (b['id'],)) == [(0,)]


def test_sin_token_responde_401(cliente):
    r = cliente.post('/api/sire/propuestas/archivo', data={'libro': 'compras', 'periodo': '2026-11'}, files={'archivo': ('a.txt', b'x')})
    assert r.status_code == 401
    assert r.json() == {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'}


def test_peticion_de_mas_de_25_mb_se_rechaza_antes_de_leerla(cliente, url_admin_bd):
    # D-228: tope del cuerpo de cualquier petición, para que nadie llene la memoria o el disco del servidor
    e = empresa(url_admin_bd)
    r = _subir(cliente, token(cliente, e['admin']), b'x' * (25 * 1024 * 1024 + 1))
    assert r.status_code == 413
    assert r.json() == {'codigo': 'TAMANO', 'mensaje': 'la petición supera 25 MB'}
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM sire_comprobante WHERE empresa_id = %s', (e['id'],)) == [(0,)]
