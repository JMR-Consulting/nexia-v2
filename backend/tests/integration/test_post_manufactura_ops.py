import uuid

from tests.integration.utils import manufactura
from tests.integration.utils.datos import cabecera, ejecutar, empresa, token, usuario_con_rol

URL = '/api/manufactura/ops'


def _ruta(nombre, etapa, orden, destino='planta', ruc=None, taller=None):
    return {'orden': orden, 'etapa': etapa, 'nombre': nombre, 'destino': destino, 'ruc_taller': ruc, 'taller': taller, 'entra': '0.000', 'sale': '0.000', 'merma': '0.000',
            'segunda': '0.000', 'en_proceso': '0.000'}


def test_crea_la_op_con_ruta_receta_y_objeto_de_costo(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = manufactura.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    r = cliente.post(URL, json={**manufactura.OP, 'item_id': m['polo'], 'ruta': [{'etapa': 'corte'}, {'etapa': 'COSTURA', 'destino': 'tercero', 'ruc_taller': '20512345671'},
                                {'etapa': 'ACABADO'}], 'materiales': [{'item_id': m['tela'], 'cantidad': '250'}, {'item_id': m['etiqueta'], 'cantidad': '1000'}]},
                     headers=cabecera(t))
    x = r.json()
    assert (r.status_code, x) == (201, {
        'id': x['id'], 'registro': 'OPR-1', 'fecha': '2026-12-01', 'entrega': '2026-12-20', 'item_id': m['polo'], 'producto': 'POLO-PIMA', 'descripcion': 'Polo pima manga corta',
        'unidad': 'NIU', 'cantidad': '1000.000', 'pedido': 'PO-4501', 'estado': 'abierta', 'motivo_anulacion': None,
        'ruta': [_ruta('Corte', 'CORTE', 1), _ruta('Costura', 'COSTURA', 2, 'tercero', '20512345671', 'Confecciones Norte S.A.C.'), _ruta('Acabado', 'ACABADO', 3)],
        'materiales': [{'linea': 1, 'item_id': m['tela'], 'codigo': 'TEL-JER', 'descripcion': 'Jersey 30/1 pima', 'unidad': 'KGM', 'cantidad': '250.0000'},
                       {'linea': 2, 'item_id': m['etiqueta'], 'codigo': 'ETQ', 'descripcion': 'Etiqueta de marca', 'unidad': 'NIU', 'cantidad': '1000.0000'}],
        'avances': []})
    # La OP es objeto de costo tipo op en el centro de producción, para que Almacenes y Compras le carguen costos
    assert ejecutar(url_admin_bd, """SELECT t.codigo, o.codigo, c.codigo FROM mfg_op m JOIN objeto_costo o ON o.id = m.objeto_costo_id JOIN tipo_objeto_costo t ON t.id = o.tipo_id
                                     JOIN centro_costo c ON c.id = o.centro_costo_id WHERE m.documento_id = %s""", (x['id'],)) == [('op', 'OPR-1', 'PRO')]


def test_sin_ruta_toma_las_etapas_de_la_empresa_en_planta(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = manufactura.preparar(url_admin_bd, e)
    r = cliente.post(URL, json={**manufactura.OP, 'item_id': m['polo']}, headers=cabecera(token(cliente, e['admin'])))
    assert (r.status_code, r.json()['ruta'], r.json()['materiales']) == (201, [_ruta('Corte', 'CORTE', 1), _ruta('Costura', 'COSTURA', 2), _ruta('Acabado', 'ACABADO', 3)], [])


def test_reglas_de_negocio_422_404(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = manufactura.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    servicio = ejecutar(url_admin_bd, """INSERT INTO item (empresa_id, codigo, descripcion, tipo, unidad_base, rubro_id)
                                         SELECT %s, 'SRV-1', 'Servicio', 'servicio', 'ZZ', rubro_id FROM item WHERE id = %s RETURNING id::text""", (e['id'], m['polo']))[0][0]
    casos = [({'item_id': servicio}, (422, 'el ítem SRV-1 es un servicio: una OP fabrica un producto')),
             ({'item_id': m['polo'], 'materiales': [{'item_id': m['polo'], 'cantidad': '1'}]}, (422, 'el producto POLO-PIMA no puede ser material de su propia OP')),
             ({'item_id': m['polo'], 'ruta': [{'etapa': 'BORDADO'}]}, (422, 'etapa inexistente: BORDADO')),
             ({'item_id': m['polo'], 'ruta': [{'etapa': 'COSTURA', 'destino': 'tercero', 'ruc_taller': '20999999991'}]},
              (422, 'el taller con RUC 20999999991 no está registrado en Terceros'))]
    for cambios, (status, mensaje) in casos:
        r = cliente.post(URL, json={**manufactura.OP, **cambios}, headers=cabecera(t))
        assert (r.status_code, r.json()) == (status, {'codigo': 'DATOS', 'mensaje': mensaje}), cambios
    falta = str(uuid.uuid4())
    r = cliente.post(URL, json={**manufactura.OP, 'item_id': falta}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (404, {'codigo': 'NO_EXISTE', 'mensaje': f'ítem inexistente: {falta}'})
    ejecutar(url_admin_bd, 'DELETE FROM mfg_etapa WHERE empresa_id = %s RETURNING 1', (e['id'],))
    r = cliente.post(URL, json={**manufactura.OP, 'item_id': m['polo']}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (422, {'codigo': 'DATOS', 'mensaje': 'la empresa no tiene etapas de producción: regístrelas o envíe la ruta de la OP'})
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM mfg_op WHERE empresa_id = %s', (e['id'],)) == [(0,)]


def test_formatos_invalidos_422(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    m = manufactura.preparar(url_admin_bd, e)
    t = token(cliente, e['admin'])
    base = {**manufactura.OP, 'item_id': m['polo']}
    for cuerpo in ({**base, 'cantidad': '0'}, {**base, 'entrega': '2026-11-30'}, {**base, 'item_id': 'POLO'}, {**base, 'ruta': []},
                   {**base, 'ruta': [{'etapa': 'CORTE'}, {'etapa': 'corte'}]}, {**base, 'ruta': [{'etapa': 'COSTURA', 'destino': 'tercero'}]},
                   {**base, 'materiales': [{'item_id': m['tela'], 'cantidad': '1'}, {'item_id': m['tela'], 'cantidad': '2'}]}, {**base, 'pedido': 'x' * 41},
                   {**base, 'ruta': [{'etapa': "C'; DROP TABLE mfg_op;--"}]}, {**base, 'extra': 1}):
        r = cliente.post(URL, json=cuerpo, headers=cabecera(t))
        assert (r.status_code, r.json()['codigo']) == (422, 'DATOS'), cuerpo
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM mfg_op WHERE empresa_id = %s', (e['id'],)) == [(0,)]


def test_sin_modulo_403_consulta_403_sin_token_401(cliente, url_admin_bd):
    e = empresa(url_admin_bd)
    t = token(cliente, e['admin'])
    r = cliente.post(URL, json={**manufactura.OP, 'item_id': str(uuid.uuid4())}, headers=cabecera(t))
    assert (r.status_code, r.json()) == (403, {'codigo': 'MODULO', 'mensaje': 'la empresa no tiene contratado el módulo Manufactura'})
    m = manufactura.preparar(url_admin_bd, e)
    assert cliente.post(URL, json={**manufactura.OP, 'item_id': m['polo']}, headers=cabecera(token(cliente, usuario_con_rol(url_admin_bd, e['id'], 'consulta')))).status_code == 403
    assert cliente.post(URL, json={**manufactura.OP, 'item_id': m['polo']}).status_code == 401
    assert ejecutar(url_admin_bd, 'SELECT count(*) FROM mfg_op WHERE empresa_id = %s', (e['id'],)) == [(0,)]
