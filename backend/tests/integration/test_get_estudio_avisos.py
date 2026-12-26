from tests.integration.utils import estudio
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token


def test_avisos_del_dia_por_destinatario_con_los_ya_enviados(cliente, url_admin_bd):
    e = empresa(url_admin_bd, es_estudio=True)
    t = token(cliente, e['admin'])
    a = estudio.cliente(cliente, t, estudio.RUC[0], 'Alfa S.A.C.', responsable=e['admin'], obligaciones=['plame'])
    b = estudio.cliente(cliente, t, estudio.RUC[1], 'Beta S.A.C.', obligaciones=['igv_renta'])
    for x, o in ((a, 'plame'), (b, 'igv_renta')):
        estudio.declarar(cliente, t, x['id'], o, '2026-09', '2026-10-15')
    cliente.put('/api/estudio/avisos/configuracion', headers=cabecera(t), json={'por_correo': True, 'por_whatsapp': True, 'correos_generales': ['equipo@estudio.pe'],
                                                                                'telefonos': [{'responsable': e['admin'], 'telefono': '51987654321'}]})
    ejecutar(url_admin_bd, """INSERT INTO est_aviso_enviado (empresa_id, tercero_id, obligacion, periodo, tipo, canal, destinatario)
                              VALUES (%s, %s, 'plame', '2026-10', 'vence_hoy', 'whatsapp', '51987654321') RETURNING 1""", (e['id'], a['id']))
    r = cliente.get('/api/estudio/avisos', headers=cabecera(t), params={'al': '2026-11-16'})
    aviso = lambda c, o, vence, tipo, enviado: {'cliente_id': c['id'], 'cliente': c['nombre'], 'obligacion': o, 'periodo': '2026-10', 'vence': vence, 'tipo': tipo,
                                                'enviado': enviado}
    assert (r.status_code, r.json()) == (200, {'al': '2026-11-16', 'destinatarios': [
        {'canal': 'correo', 'destinatario': e['admin'].lower(), 'avisos': [aviso(a, 'plame', '2026-11-16', 'vence_hoy', False)]},
        {'canal': 'whatsapp', 'destinatario': '51987654321', 'avisos': [aviso(a, 'plame', '2026-11-16', 'vence_hoy', True)]},
        {'canal': 'correo', 'destinatario': 'equipo@estudio.pe', 'avisos': [aviso(b, 'igv_renta', '2026-11-17', 'por_vencer', False)]}]})
    # otro estudio no ve estos avisos
    assert cliente.get('/api/estudio/avisos', headers=cabecera(token(cliente, empresa(url_admin_bd, es_estudio=True)['admin'])), params={'al': '2026-11-16'}).json() == {
        'al': '2026-11-16', 'destinatarios': []}


def test_fecha_invalida_422_sin_modulo_403_y_sin_token_401(cliente, url_admin_bd):
    t = token(cliente, empresa(url_admin_bd, es_estudio=True)['admin'])
    assert cliente.get('/api/estudio/avisos', headers=cabecera(t), params={'al': '2026-02-30'}).status_code == 422
    r = cliente.get('/api/estudio/avisos', headers=cabecera(token(cliente, empresa(url_admin_bd)['admin'])))
    assert (r.status_code, r.json()['codigo']) == (403, 'MODULO')
    r = cliente.get('/api/estudio/avisos')
    assert (r.status_code, r.json()) == (401, {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'})
