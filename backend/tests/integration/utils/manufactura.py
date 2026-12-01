"""Datos de apoyo para las pruebas de Manufactura (D-161)."""
from tests.integration.utils.datos import cabecera, ejecutar


def activar(url: str, e: dict) -> None:
    ejecutar(url, """INSERT INTO modulo_empresa (empresa_id, modulo, edicion, estado, fecha_corte, vigencia)
                     VALUES (%s, 'manufactura', 'manufactura', 'activo', '2026-01-01', daterange('2026-01-01', NULL)) RETURNING modulo""", (e['id'],))


def preparar(url: str, e: dict) -> dict:
    """Manufactura activa; etapas CORTE, COSTURA, ACABADO; la prenda POLO-PIMA, la tela TEL-JER y el avío ETQ; el taller Confecciones Norte (RUC 20512345671)."""
    activar(url, e)
    for i, (c, n) in enumerate((('CORTE', 'Corte'), ('COSTURA', 'Costura'), ('ACABADO', 'Acabado')), 1):
        ejecutar(url, 'INSERT INTO mfg_etapa (empresa_id, codigo, nombre, orden) VALUES (%s,%s,%s,%s) RETURNING codigo', (e['id'], c, n, i))
    rubro = ejecutar(url, "INSERT INTO rubro (empresa_id, codigo, nombre, afecta_almacen, metodo_valuacion) VALUES (%s,'MPR','Materiales y productos',false,'promedio') RETURNING id::text",
                     (e['id'],))[0][0]
    item = lambda codigo, desc, tipo, unidad: ejecutar(url, """INSERT INTO item (empresa_id, codigo, descripcion, tipo, unidad_base, rubro_id) VALUES (%s,%s,%s,%s,%s,%s)
                                                              RETURNING id::text""", (e['id'], codigo, desc, tipo, unidad, rubro))[0][0]
    taller = ejecutar(url, """INSERT INTO tercero (empresa_id, tipo_documento, numero_documento, nombre, es_proveedor) VALUES (%s,'6','20512345671','Confecciones Norte S.A.C.',true)
                              RETURNING id::text""", (e['id'],))[0][0]
    return {'polo': item('POLO-PIMA', 'Polo pima manga corta', 'prenda', 'NIU'), 'tela': item('TEL-JER', 'Jersey 30/1 pima', 'tela', 'KGM'),
            'etiqueta': item('ETQ', 'Etiqueta de marca', 'avio', 'NIU'), 'taller': taller}


OP = {'fecha': '2026-12-01', 'entrega': '2026-12-20', 'cantidad': '1000', 'pedido': 'PO-4501'}


def op(cliente_http, t: str, m: dict, **cambios) -> dict:
    """OP de 1,000 POLO-PIMA para el pedido PO-4501, con Costura en el taller Confecciones Norte y receta de 250 kg de tela y 1,000 etiquetas."""
    cuerpo = {**OP, 'item_id': m['polo'], 'ruta': [{'etapa': 'CORTE'}, {'etapa': 'COSTURA', 'destino': 'tercero', 'ruc_taller': '20512345671'}, {'etapa': 'ACABADO'}],
              'materiales': [{'item_id': m['tela'], 'cantidad': '250'}, {'item_id': m['etiqueta'], 'cantidad': '1000'}], **cambios}
    r = cliente_http.post('/api/manufactura/ops', json=cuerpo, headers=cabecera(t))
    assert r.status_code == 201, r.text
    return r.json()
