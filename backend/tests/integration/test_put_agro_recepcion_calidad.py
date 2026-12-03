import uuid

from tests.integration.utils import agro
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol

CALIDAD = {'fecha': '2026-12-02', 'muestra': '5.000', 'dictamen': 'aceptado_descuento', 'descuento': '2.50', 'observacion': 'Humedad sobre el límite',
           'parametros': [{'codigo': 'humedad', 'valor': '14.2'}, {'codigo': 'ASTA', 'valor': '135'}],
           'defectos': [{'codigo': 'mancha', 'porcentaje': '3.25'}],
           'clases': [{'calibre': 'g', 'categoria': 'extra', 'porcentaje': '60'}, {'calibre': 'M', 'categoria': 'PRIMERA', 'porcentaje': '30.5'},
                      {'calibre': 'C', 'categoria': 'SEGUNDA', 'porcentaje': '9.5'}]}


def test_registra_la_calidad_con_kilos_por_calibre_y_categoria(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = agro.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    agro.ficha(cliente, t, m)
    rec = agro.recepcion(cliente, t, m)
    r = cliente.put(f"/api/agro/recepciones/{rec['id']}/calidad", json=CALIDAD, headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'contador'))))
    assert (r.status_code, r.json()) == (200, {**rec, 'estado': 'aceptado_descuento', 'calidad': {
        'fecha': '2026-12-02', 'muestra': '5.000', 'dictamen': 'aceptado_descuento', 'descuento': '2.50', 'observacion': 'Humedad sobre el límite',
        'parametros': [{'codigo': 'ASTA', 'nombre': 'Color ASTA', 'unidad': 'ASTA', 'valor': '135.000', 'minimo': '120.000', 'maximo': None, 'fuera_de_rango': False},
                       {'codigo': 'HUMEDAD', 'nombre': 'Humedad', 'unidad': '%', 'valor': '14.200', 'minimo': None, 'maximo': '14.000', 'fuera_de_rango': True}],
        'defectos': [{'codigo': 'MANCHA', 'nombre': 'Mancha', 'porcentaje': '3.25'}],
        'clases': [{'calibre': 'G', 'categoria': 'EXTRA', 'porcentaje': '60.00', 'kilos': '1200.000'},
                   {'calibre': 'M', 'categoria': 'PRIMERA', 'porcentaje': '30.50', 'kilos': '610.000'},
                   {'calibre': 'C', 'categoria': 'SEGUNDA', 'porcentaje': '9.50', 'kilos': '190.000'}]}})
    assert ejecutar(url_admin_bd, 'SELECT dictamen, descuento::text FROM agr_calidad WHERE recepcion_id = %s', (rec['id'],)) == [('aceptado_descuento', '2.50')]
    assert ejecutar(url_admin_bd, 'SELECT sum(porcentaje)::text FROM agr_calidad_clase WHERE recepcion_id = %s', (rec['id'],)) == [('100.00',)]


def test_corregir_la_calidad_reemplaza_sin_tocar_otra_recepcion(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = agro.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    agro.ficha(cliente, t, m)
    a = agro.recepcion(cliente, t, m)
    b = agro.recepcion(cliente, t, m, guia='EG01-126')
    cliente.put(f"/api/agro/recepciones/{a['id']}/calidad", json=CALIDAD, headers=cabecera(t))
    cliente.put(f"/api/agro/recepciones/{b['id']}/calidad", json=CALIDAD, headers=cabecera(t))
    r = cliente.put(f"/api/agro/recepciones/{a['id']}/calidad", json={'fecha': '2026-12-03', 'muestra': '4', 'dictamen': 'rechazado', 'observacion': 'Hongo en el lote',
                    'defectos': [{'codigo': 'HONGO', 'porcentaje': '18'}]}, headers=cabecera(t))
    q = r.json()['calidad']
    assert (r.status_code, r.json()['estado'], q['dictamen'], q['descuento'], q['parametros'], q['clases'], q['defectos']) == (
        200, 'rechazado', 'rechazado', None, [], [], [{'codigo': 'HONGO', 'nombre': 'Hongo', 'porcentaje': '18.00'}])
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM agr_calidad_clase WHERE recepcion_id = %s', (b['id'],)) == [(3,)]
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM agr_calidad_clase WHERE recepcion_id = %s', (a['id'],)) == [(0,)]


def test_codigos_fuera_de_la_ficha_muestra_mayor_y_fecha_anterior_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = agro.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    agro.ficha(cliente, t, m)
    rec = agro.recepcion(cliente, t, m)
    url = f"/api/agro/recepciones/{rec['id']}/calidad"
    r = cliente.put(url, json={**CALIDAD, 'parametros': [{'codigo': 'BRIX', 'valor': '1'}], 'defectos': [{'codigo': 'ROTO', 'porcentaje': '1'}],
                               'clases': [{'calibre': 'XL', 'categoria': 'EXTRA', 'porcentaje': '100'}]}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'no están en la ficha de PAP-SEC ni en la tabla de defectos: calibre XL, defecto ROTO, parámetro BRIX'})
    r = cliente.put(url, json={**CALIDAD, 'muestra': '2000.001'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'la muestra pasa los 2000.000 kg netos de TBR-1'})
    r = cliente.put(url, json={**CALIDAD, 'fecha': '2026-12-01'}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'la calidad no puede ser anterior a la recepción TBR-1 (2026-12-02)'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM agr_calidad WHERE recepcion_id = %s', (rec['id'],)) == [(0,)]


def test_recepcion_ya_liquidada_no_cambia_su_calidad_409(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    m = agro.preparar_liquidacion(url_admin_bd, cliente, e, t)
    rec = agro.aceptada(cliente, t, m)
    cliente.post('/api/agro/liquidaciones', json={'fecha': '2026-12-03', 'productor_documento': '41234567', 'comprobante': '04', 'serie': 'E001', 'numero': '7',
                 'afectacion': 'exonerado', 'recepciones': [rec['id']]}, headers=cabecera(t))
    r = cliente.put(f"/api/agro/recepciones/{rec['id']}/calidad", json=CALIDAD, headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'ESTADO', 'mensaje': 'la recepción TBR-1 ya se liquidó al productor en LQA-1'})
    assert ejecutar(url_admin_bd, 'SELECT dictamen FROM agr_calidad WHERE recepcion_id = %s', (rec['id'],)) == [('aceptado',)]


def test_recepcion_anulada_409_inexistente_404(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = agro.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    agro.ficha(cliente, t, m)
    rec = agro.recepcion(cliente, t, m)
    ejecutar(url_admin_bd, "UPDATE documento SET estado = 'anulado' WHERE id = %s RETURNING 1", (rec['id'],))
    r = cliente.put(f"/api/agro/recepciones/{rec['id']}/calidad", json=CALIDAD, headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'ESTADO', 'mensaje': 'la recepción TBR-1 está anulada'})
    r = cliente.put(f'/api/agro/recepciones/{uuid.uuid4()}/calidad', json=CALIDAD, headers=cabecera(t))
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'recepción inexistente'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM agr_calidad WHERE empresa_id = %s', (e['id'],)) == [(0,)]


def test_reparto_dictamen_y_campos_invalidos_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = agro.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    agro.ficha(cliente, t, m)
    rec = agro.recepcion(cliente, t, m)
    url = f"/api/agro/recepciones/{rec['id']}/calidad"
    for cuerpo in ({**CALIDAD, 'clases': CALIDAD['clases'][:2]}, {**CALIDAD, 'descuento': None}, {**CALIDAD, 'dictamen': 'aceptado'},
                   {**CALIDAD, 'dictamen': 'rechazado', 'descuento': None, 'observacion': None}, {**CALIDAD, 'clases': CALIDAD['clases'] + [CALIDAD['clases'][0]]},
                   {**CALIDAD, 'defectos': [{'codigo': 'MANCHA', 'porcentaje': '0'}]}, {**CALIDAD, 'muestra': '0'}, {**CALIDAD, 'x': 1},
                   {**CALIDAD, 'observacion': '<script>x</script>' * 20}, {**CALIDAD, 'parametros': [{'codigo': "H'--", 'valor': '1'}]}):
        r = cliente.put(url, json=cuerpo, headers=cabecera(t))
        assert (r.status_code, r.json()['codigo']) == (422, 'DATOS'), cuerpo
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM agr_calidad WHERE recepcion_id = %s', (rec['id'],)) == [(0,)]


def test_sin_permiso_403_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = agro.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    agro.ficha(cliente, t, m)
    rec = agro.recepcion(cliente, t, m)
    url = f"/api/agro/recepciones/{rec['id']}/calidad"
    r = cliente.put(url, json=CALIDAD, headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))))
    assert (r.status_code, r.json()['codigo']) == (403, 'NX011')
    assert cliente.put(url, json=CALIDAD).status_code == 401
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM agr_calidad WHERE empresa_id = %s', (e['id'],)) == [(0,)]
