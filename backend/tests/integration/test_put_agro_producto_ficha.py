import uuid

from tests.integration.utils import agro
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol


def test_guarda_calibres_categorias_y_parametros_en_su_orden(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = agro.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    r = cliente.put(f"/api/agro/productos/{m['paprika']}/ficha", json={**agro.FICHA, 'calibres': [{'codigo': 'g', 'nombre': 'Grande'}, {'codigo': 'm', 'nombre': 'Mediano'}]},
                    headers=cabecera(t))
    assert (r.status_code, r.json()) == (200, {'item_id': m['paprika'], 'producto': 'PAP-SEC', 'descripcion': 'Páprika seca entera',
                                               'calibres': [{'codigo': 'G', 'nombre': 'Grande', 'orden': 1}, {'codigo': 'M', 'nombre': 'Mediano', 'orden': 2}],
                                               'categorias': [{'codigo': 'EXTRA', 'nombre': 'Extra', 'orden': 1}, {'codigo': 'PRIMERA', 'nombre': 'Primera', 'orden': 2},
                                                              {'codigo': 'SEGUNDA', 'nombre': 'Segunda', 'orden': 3}],
                                               'parametros': [{'codigo': 'ASTA', 'nombre': 'Color ASTA', 'unidad': 'ASTA', 'minimo': '120.000', 'maximo': None},
                                                              {'codigo': 'HUMEDAD', 'nombre': 'Humedad', 'unidad': '%', 'minimo': None, 'maximo': '14.000'}]})
    assert ejecutar(url_admin_bd, 'SELECT tipo, count(*) FROM agr_clasificacion WHERE item_id = %s GROUP BY tipo ORDER BY tipo', (m['paprika'],)) == [('calibre', 2), ('categoria', 3)]


def test_reemplaza_la_ficha_sin_tocar_la_de_otro_producto(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = agro.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    agro.ficha(cliente, t, m)
    agro.ficha(cliente, t, m, 'ajo')
    r = cliente.put(f"/api/agro/productos/{m['paprika']}/ficha", json={'calibres': [{'codigo': 'U', 'nombre': 'Único'}], 'categorias': [{'codigo': 'EXP', 'nombre': 'Exportable'}]},
                    headers=cabecera(t))
    assert (r.status_code, r.json()['calibres'], r.json()['parametros']) == (200, [{'codigo': 'U', 'nombre': 'Único', 'orden': 1}], [])
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM agr_clasificacion WHERE item_id = %s', (m['ajo'],)) == [(6,)]
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM agr_parametro WHERE item_id = %s', (m['ajo'],)) == [(2,)]


def test_no_quita_lo_ya_usado_en_una_calidad_409(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = agro.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    agro.ficha(cliente, t, m)
    rec = agro.recepcion(cliente, t, m)
    r = cliente.put(f"/api/agro/recepciones/{rec['id']}/calidad", json={'fecha': '2026-12-02', 'muestra': '5.000', 'dictamen': 'aceptado',
                    'parametros': [{'codigo': 'HUMEDAD', 'valor': '12.5'}], 'clases': [{'calibre': 'G', 'categoria': 'EXTRA', 'porcentaje': '100'}]}, headers=cabecera(t))
    assert r.status_code == 200
    r = cliente.put(f"/api/agro/productos/{m['paprika']}/ficha", json={'calibres': [{'codigo': 'M', 'nombre': 'Mediano'}], 'categorias': [{'codigo': 'PRIMERA', 'nombre': 'Primera'}]},
                    headers=cabecera(t))
    assert (r.status_code, r.json()) == (409, {'codigo': 'EN_USO', 'mensaje': 'no se puede quitar calibre G, categoría EXTRA, parámetro HUMEDAD: ya se usó en la calidad de una recepción'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM agr_clasificacion WHERE item_id = %s', (m['paprika'],)) == [(6,)]


def test_producto_no_agricola_422_inexistente_404_datos_invalidos_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = agro.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    servicio = agro.producto(url_admin_bd, e, 'SRV-FLETE', 'Flete', 'servicio')
    r = cliente.put(f'/api/agro/productos/{servicio}/ficha', json=agro.FICHA, headers=cabecera(t))
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'el ítem SRV-FLETE no es un producto agrícola'})
    r = cliente.put(f'/api/agro/productos/{uuid.uuid4()}/ficha', json=agro.FICHA, headers=cabecera(t))
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': 'producto inexistente'})
    url = f"/api/agro/productos/{m['paprika']}/ficha"
    for cuerpo in ({**agro.FICHA, 'calibres': []}, {**agro.FICHA, 'calibres': [{'codigo': 'G', 'nombre': 'A'}, {'codigo': 'g', 'nombre': 'B'}]},
                   {**agro.FICHA, 'parametros': [{'codigo': 'H', 'nombre': 'Humedad', 'unidad': '%', 'minimo': '15', 'maximo': '14'}]},
                   {**agro.FICHA, 'categorias': [{'codigo': 'E X', 'nombre': 'Extra'}]}, {**agro.FICHA, 'x': 1}, {'calibres': agro.FICHA['calibres']},
                   {**agro.FICHA, 'calibres': [{'codigo': 'G', 'nombre': '<img src=x onerror=alert(1)>' * 3}]}):
        r = cliente.put(url, json=cuerpo, headers=cabecera(t))
        assert (r.status_code, r.json()['codigo']) == (422, 'DATOS'), cuerpo
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM agr_clasificacion WHERE empresa_id = %s', (e['id'],)) == [(0,)]


def test_sin_permiso_403_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = agro.preparar(url_admin_bd, e)
    url = f"/api/agro/productos/{m['paprika']}/ficha"
    r = cliente.put(url, json=agro.FICHA, headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta'))))
    assert (r.status_code, r.json()['codigo']) == (403, 'NX011')
    assert cliente.put(url, json=agro.FICHA).status_code == 401
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM agr_clasificacion WHERE empresa_id = %s', (e['id'],)) == [(0,)]
