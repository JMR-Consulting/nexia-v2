"""GET /api/contabilidad/vencimientos: los vencimientos de la propia empresa, sin contratar Estudio contable (D-230)."""
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol

# cronograma 2027 (R.S. 281-2022/SUNAT) para RUC terminado en 4 o 5: Anexo I del 14.º día hábil y Anexo II del 13.º
ANEXO_I = ['2027-02-18', '2027-03-18', '2027-04-20', '2027-05-20', '2027-06-21', '2027-07-20', '2027-08-20', '2027-09-20', '2027-10-21', '2027-11-19',
           '2027-12-22', '2028-01-20']
ANEXO_II = ['2027-02-17', '2027-03-17', '2027-04-19', '2027-05-19', '2027-06-18', '2027-07-19', '2027-08-19', '2027-09-17', '2027-10-20', '2027-11-18',
            '2027-12-21', '2028-01-19']


def _empresa_con_ruc(url, ruc):
    e = empresa(url)
    ejecutar(url, 'UPDATE empresa SET ruc = %s WHERE id = %s RETURNING 1', (ruc, e['id']))
    return e


def test_vencimientos_del_ruc_de_la_empresa_con_el_estado_del_plazo(cliente, url_admin_bd):
    e = _empresa_con_ruc(url_admin_bd, '20600000684')
    r = cliente.get('/api/contabilidad/vencimientos?anio=2027&obligacion=igv_renta&obligacion=registros&al=2027-02-15',
                    headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))))
    assert r.status_code == 200
    filas = []
    for m in range(12):
        p = f'2027-{m + 1:02d}'
        filas.append({'periodo': p, 'obligacion': 'igv_renta', 'nombre': 'PDT 621 IGV-Renta mensual', 'anexo': 'I', 'vence': ANEXO_I[m],
                      'plazo': 'por_vencer' if m == 0 else 'en_plazo'})
        filas.append({'periodo': p, 'obligacion': 'registros', 'nombre': 'Registros electrónicos RVIE y RCE', 'anexo': 'II', 'vence': ANEXO_II[m],
                      'plazo': 'por_vencer' if m == 0 else 'en_plazo'})
    assert r.json() == {'ruc': '20600000684', 'grupo': '4-5', 'vencimientos': filas}


def test_vencido_sin_cronograma_y_buen_contribuyente(cliente, url_admin_bd):
    e = _empresa_con_ruc(url_admin_bd, '20600000765')   # termina en 5: mismo grupo 4-5
    t = token(cliente, e['admin'])
    r = cliente.get('/api/contabilidad/vencimientos?anio=2027&obligacion=plame&al=2027-03-19', headers=cabecera(t))
    assert r.status_code == 200
    assert [(x['periodo'], x['vence'], x['plazo']) for x in r.json()['vencimientos'][:3]] == [
        ('2027-01', '2027-02-18', 'vencido'), ('2027-02', '2027-03-18', 'vencido'), ('2027-03', '2027-04-20', 'en_plazo')]
    r = cliente.get('/api/contabilidad/vencimientos?anio=2027&obligacion=plame&buen_contribuyente=true&al=2027-02-01', headers=cabecera(t))
    assert (r.json()['grupo'], r.json()['vencimientos'][0]['vence'], r.json()['vencimientos'][11]['vence']) == ('buc', '2027-02-23', '2028-01-25')
    r = cliente.get('/api/contabilidad/vencimientos?anio=2028&obligacion=plame&al=2027-02-01', headers=cabecera(t))
    assert r.json()['vencimientos'][0] == {'periodo': '2028-01', 'obligacion': 'plame', 'nombre': 'PLAME (PDT 601)', 'anexo': 'I', 'vence': None, 'plazo': 'sin_cronograma'}


def test_sin_modulo_contabilidad_403(cliente, url_admin_bd):
    e = empresa(url_admin_bd, edicion='confeccion')
    r = cliente.get('/api/contabilidad/vencimientos?anio=2027', headers=cabecera(token(cliente, e['admin'])))
    assert r.status_code == 403
    assert r.json() == {'codigo': 'MODULO', 'mensaje': 'la empresa no tiene contratado el módulo Contabilidad'}


def test_datos_invalidos_422_y_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    for q in ('', '?anio=2019', '?anio=2027&obligacion=renta_anual', '?anio=2027&al=2027-13-01', '?anio=abc'):
        assert cliente.get('/api/contabilidad/vencimientos' + q, headers=cabecera(t)).status_code == 422, q
    r = cliente.get('/api/contabilidad/vencimientos?anio=2027')
    assert r.status_code == 401
    assert r.json() == {'codigo': 'NX005', 'mensaje': 'falta el token de sesión'}
