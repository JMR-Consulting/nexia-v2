"""GET /api/cobranza-cuotas/hoja: hoja de control de la semana o del mes por chofer y día, con su texto para WhatsApp (D-266)."""
from tests.integration.utils import cobranza_cuotas as cbc
from tests.integration.utils.datos import (
    cabecera,
    ejecutar,
    empresa,
    token,
)

URL = '/api/cobranza-cuotas/hoja'
DIAS = [{'fecha': f'2026-12-{d}', 'rotulo': r} for d, r in (('14', 'L14'), ('15', 'M15'), ('16', 'M16'), ('17', 'J17'), ('18', 'V18'), ('19', 'S19'), ('20', 'D20'))]


def _p(v):
    return {'estado': 'pagado', 'importe': v}


VACIA, LIBRE, DEBE = {'estado': '', 'importe': None}, {'estado': 'libre', 'importe': None}, {'estado': 'debe', 'importe': None}


def test_semana_por_paradero_con_pagos_a_medias_libres_y_sin_pagar(cliente, url_admin_bd):
    e = empresa(url_admin_bd, edicion='micro')
    t = token(cliente, e['admin'])
    cliente.put('/api/cobranza-cuotas/configuracion', headers=cabecera(t), json={'nombre': 'Taxis de prueba', 'asociado': 'chofer', 'grupo': 'paradero'})
    centro = cliente.post('/api/cobranza-cuotas/grupos', headers=cabecera(t), json={'nombre': 'Centro'}).json()['id']
    norte = cliente.post('/api/cobranza-cuotas/grupos', headers=cabecera(t), json={'nombre': 'Norte'}).json()['id']
    c = {}
    for codigo, nombre, grupo in (('07', 'Luis Rojas', centro), ('08', 'Pedro Soto', centro), ('09', 'Raúl Vega', norte), ('10', 'Ana Ríos', centro), ('11', 'Beto Cruz', centro)):
        c[codigo] = cliente.post('/api/cobranza-cuotas/asociados', headers=cabecera(t), json={'codigo': codigo, 'nombre': nombre, 'grupo_id': grupo}).json()['id']
    # Beto se desactiva antes de cargar: no aparece; Ana se desactiva después del primer día: aparece con lo que se le cargó
    cliente.put(f"/api/cobranza-cuotas/asociados/{c['11']}", headers=cabecera(t), json={'codigo': '11', 'nombre': 'Beto Cruz', 'grupo_id': centro, 'activo': False})
    r = cliente.post('/api/cobranza-cuotas/cuotas', headers=cabecera(t), json={'nombre': 'Cuota diaria', 'importe': '10.00', 'periodicidad': 'diaria', 'dias': [1, 2, 3, 4, 5, 6]})
    assert r.status_code == 201, r.text
    cbc.generar(cliente, t, '2026-12-14')
    cliente.put(f"/api/cobranza-cuotas/asociados/{c['10']}", headers=cabecera(t), json={'codigo': '10', 'nombre': 'Ana Ríos', 'grupo_id': centro, 'activo': False})
    for dia in ('15', '16', '17', '18', '19', '21'):
        cbc.generar(cliente, t, f'2026-12-{dia}')
    cbc.cobrar(cliente, t, c['07'], '60.00', fecha='2026-12-20')
    cbc.cobrar(cliente, t, c['08'], '25.00', fecha='2026-12-20', medio='yape')
    r = cliente.get(URL, headers=cabecera(t), params={'periodo': 'semana', 'fecha': '2026-12-16', 'grupo_id': centro})
    assert r.status_code == 200
    assert r.json() == {
        'periodo': 'semana', 'desde': '2026-12-14', 'hasta': '2026-12-20', 'grupo': 'Centro', 'titulo': 'Taxis de prueba · Centro · semana del 14 de diciembre',
        'dias': DIAS,
        'filas': [
            {'n': 1, 'asociado_id': c['07'], 'codigo': '07', 'nombre': 'Luis Rojas', 'celdas': [_p('10.00')] * 6 + [LIBRE], 'total': '60.00',
             'pagos': 6, 'a_medias': 0, 'sin_pagar': 0, 'libres': 1},
            {'n': 2, 'asociado_id': c['08'], 'codigo': '08', 'nombre': 'Pedro Soto',
             'celdas': [_p('10.00'), _p('10.00'), {'estado': 'parcial', 'importe': '5.00'}, DEBE, DEBE, DEBE, LIBRE], 'total': '25.00',
             'pagos': 2, 'a_medias': 1, 'sin_pagar': 3, 'libres': 1},
            {'n': 3, 'asociado_id': c['10'], 'codigo': '10', 'nombre': 'Ana Ríos', 'celdas': [DEBE] + [VACIA] * 5 + [LIBRE], 'total': '0.00',
             'pagos': 0, 'a_medias': 0, 'sin_pagar': 1, 'libres': 1}],
        'totales_dia': ['20.00', '20.00', '15.00', '10.00', '10.00', '10.00', '0.00'], 'total': '85.00',
        'texto': '*Taxis de prueba · Centro · semana del 14 de diciembre*\n1. Luis Rojas: S/ 60.00 · 6 pagos · 1 libre\n'
                 '2. Pedro Soto: S/ 25.00 · 2 pagos · 1 a medias · 1 libre · 3 sin pagar\n3. Ana Ríos: S/ 0.00 · 0 pagos · 1 libre · 1 sin pagar\n*Total: S/ 85.00*'}
    r = cliente.get(URL, headers=cabecera(t), params={'periodo': 'mes', 'fecha': '2026-12-16'})
    h = r.json()
    assert (r.status_code, h['desde'], h['hasta'], h['grupo'], h['titulo'], len(h['dias']), h['total']) == (
        200, '2026-12-01', '2026-12-31', None, 'Taxis de prueba · Todos · diciembre de 2026', 31, '85.00')
    assert [(f['codigo'], f['pagos'], f['sin_pagar'], f['libres']) for f in h['filas']] == [('07', 6, 1, 2), ('08', 2, 4, 2), ('09', 0, 7, 2), ('10', 0, 1, 2)]
    # los domingos 6 y 13 no son libres: aún no tenían cuota; el 20 y el 27 sí
    assert (h['filas'][2]['celdas'][5], h['filas'][2]['celdas'][19], h['filas'][2]['celdas'][20], h['filas'][2]['celdas'][26]) == (VACIA, LIBRE, DEBE, LIBRE)
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM cbc_cargo WHERE empresa_id = %s', (e['id'],)) == [(22,)]


def test_sin_cuotas_diarias_no_hay_libres_y_no_muestra_otra_empresa(cliente, url_admin_bd):
    t = token(cliente, empresa(url_admin_bd, edicion='micro')['admin'])
    ids = cbc.junta(cliente, t)
    cbc.generar(cliente, t, '2026-12-14')
    otra = token(cliente, empresa(url_admin_bd, edicion='micro')['admin'])
    cbc.junta(cliente, otra)
    r = cliente.get(URL, headers=cabecera(t), params={'periodo': 'semana', 'fecha': '2026-12-14'})
    assert r.status_code == 200
    assert [(f['codigo'], f['celdas'], f['total']) for f in r.json()['filas']] == [('A-01', [VACIA] * 7, '0.00'), ('A-02', [VACIA] * 7, '0.00')]
    assert r.json()['texto'] == '*Junta de prueba · Todos · semana del 14 de diciembre*\n1. Rosa Quispe: S/ 0.00 · 0 pagos\n2. Juan Pérez: S/ 0.00 · 0 pagos\n*Total: S/ 0.00*'
    r = cliente.get(URL, headers=cabecera(otra), params={'periodo': 'semana', 'fecha': '2026-12-14', 'grupo_id': ids['pabellon_a']})
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'grupo inexistente'})


def test_datos_invalidos_sin_configurar_sin_modulo_y_sin_token(cliente, url_admin_bd):
    t = token(cliente, empresa(url_admin_bd, edicion='micro')['admin'])
    base = {'periodo': 'semana', 'fecha': '2026-12-14'}
    r = cliente.get(URL, headers=cabecera(t), params=base)
    assert (r.status_code, r.json()) == (409, {'codigo': 'CONFIGURACION', 'mensaje': 'configure primero la organización'})
    for cambio in ({'periodo': 'dia'}, {'periodo': None}, {'fecha': '14/12/2026'}, {'fecha': "2026-12-14' OR '1'='1"}, {'grupo_id': 'x'}):
        params = {k: v for k, v in {**base, **cambio}.items() if v is not None}
        assert cliente.get(URL, headers=cabecera(t), params=params).status_code == 422, cambio
    r = cliente.get(URL, headers=cabecera(t), params={**base, 'fecha': '2999-01-01'})
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'la fecha no puede ser posterior a hoy'})
    r = cliente.get(URL, headers=cabecera(token(cliente, empresa(url_admin_bd)['admin'])), params=base)
    assert (r.status_code, r.json()['codigo']) == (403, 'MODULO')
    assert cliente.get(URL, params=base).status_code == 401
    assert cliente.get(URL, headers={'Authorization': 'Bearer falso'}, params=base).status_code == 401
