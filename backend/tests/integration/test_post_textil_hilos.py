import uuid

from tests.integration.utils import textil
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol

URL = '/api/textil/hilos'


def test_ingresa_el_lote_de_hilo_con_su_guia_en_kilos(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = textil.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    r = cliente.post(URL, json={**textil.INGRESO, 'item_id': m['hilo'], 'guia': 't001-4587', 'lote': 'l-2611'}, headers=cabecera(t))
    x = r.json()
    assert (r.status_code, x) == (201, {'id': x['id'], 'registro': 'IHL-1', 'fecha': '2026-11-10', 'guia': 'T001-4587', 'dueno': 'propio', 'ruc': '20131312955',
                                        'remitente': 'Hilados del Sur S.A.C.', 'item_id': m['hilo'], 'hilo': 'HIL-30-1', 'descripcion': 'Hilo algodón pima 30/1 peinado',
                                        'lote': 'L-2611', 'bultos': 20, 'conos': 240, 'peso_bruto': '1015.500', 'tara': '15.500', 'neto': '1000.000',
                                        'asignado': '0.000', 'saldo': '1000.000'})
    # Persistencia: documento IHL confirmado a nombre del remitente
    assert ejecutar(url_admin_bd, """SELECT d.estado, d.tercero_id::text, l.lote FROM tex_lote_hilo l JOIN documento d ON d.id = l.documento_id
                                     WHERE l.documento_id = %s""", (x['id'],)) == [('confirmado', m['proveedor'], 'L-2611')]


def test_hilo_del_cliente_y_mismo_lote_y_guia_409(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = textil.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    x = textil.ingreso(cliente, t, m, ruc_remitente='20100047218', dueno='cliente', conos=None, tara='0')
    assert (x['dueno'], x['remitente'], x['conos'], x['neto']) == ('cliente', 'Confecciones Andinas S.A.C.', None, '1015.500')
    r = cliente.post(URL, json={**textil.INGRESO, 'item_id': m['hilo'], 'ruc_remitente': '20100047218', 'dueno': 'cliente'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'DUPLICADO', 'mensaje': 'el lote L-2611 de la guía T001-4587 ya ingresó en IHL-1'})
    r = cliente.post(URL, json={**textil.INGRESO, 'item_id': m['hilo'], 'lote': 'L-2612'}, headers=cabecera(t))
    assert (r.status_code, r.json()['registro']) == (201, 'IHL-2')
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM tex_lote_hilo WHERE empresa_id = %s', (e['id'],)) == [(2,)]


def test_item_que_no_es_hilo_remitente_no_registrado_e_inexistente(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = textil.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    ejecutar(url_admin_bd, "UPDATE item SET tipo = 'tela' WHERE id = %s RETURNING 1", (m['hilo'],))
    r = cliente.post(URL, json={**textil.INGRESO, 'item_id': m['hilo']}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'el ítem HIL-30-1 no es un hilo'})
    r = cliente.post(URL, json={**textil.INGRESO, 'item_id': m['hilo'], 'ruc_remitente': '20100070970'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'el proveedor o cliente con RUC 20100070970 no está registrado en Terceros'})
    r = cliente.post(URL, json={**textil.INGRESO, 'item_id': str(uuid.uuid4())}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'hilo inexistente'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM tex_lote_hilo WHERE empresa_id = %s', (e['id'],)) == [(0,)]


def test_pesos_guia_y_campos_invalidos_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = textil.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    base = {**textil.INGRESO, 'item_id': m['hilo']}
    for cuerpo in ({**base, 'tara': '1015.500'}, {**base, 'peso_bruto': '0'}, {**base, 'peso_bruto': '10.1234'}, {**base, 'guia': 'GUIA 1'},
                   {**base, 'dueno': 'tercero'}, {**base, 'bultos': 0}, {**base, 'metros': '100'}, {k: v for k, v in base.items() if k != 'lote'},
                   {**base, 'lote': "L'; DROP TABLE tex_lote_hilo;--" * 2}):
        r = cliente.post(URL, json=cuerpo, headers=cabecera(t))
        assert (r.status_code, r.json()['codigo']) == (422, 'DATOS'), cuerpo
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM tex_lote_hilo WHERE empresa_id = %s', (e['id'],)) == [(0,)]


def test_sin_textil_403_consulta_403_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = textil.preparar(url_admin_bd, e)
    ejecutar(url_admin_bd, "UPDATE modulo_empresa SET estado = 'suspendido' WHERE empresa_id = %s AND modulo = 'textil' RETURNING 1", (e['id'],))
    r = cliente.post(URL, json={**textil.INGRESO, 'item_id': m['hilo']}, headers=cabecera(token(cliente, e['admin'])))
    assert (r.status_code, r.json()) == (403, {'codigo': 'MODULO', 'mensaje': 'la empresa no tiene contratado el módulo Textil'})
    ejecutar(url_admin_bd, "UPDATE modulo_empresa SET estado = 'activo' WHERE empresa_id = %s AND modulo = 'textil' RETURNING 1", (e['id'],))
    r = cliente.post(URL, json={**textil.INGRESO, 'item_id': m['hilo']}, headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))))
    assert r.status_code == 403
    assert cliente.post(URL, json={**textil.INGRESO, 'item_id': m['hilo']}).status_code == 401
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM tex_lote_hilo WHERE empresa_id = %s', (e['id'],)) == [(0,)]
