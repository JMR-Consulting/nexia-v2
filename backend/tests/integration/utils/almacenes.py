"""Utilidad: empresa con el módulo Almacenes activo y maestros de bienes (no son lo que se prueba)."""
from tests.integration.utils.datos import ejecutar


def activar(url: str, e: dict) -> None:
    ejecutar(url, """INSERT INTO modulo_empresa (empresa_id, modulo, edicion, estado, fecha_corte, vigencia)
                     VALUES (%s, 'almacenes', 'contable', 'activo', '2026-01-01', daterange('2026-01-01', NULL)) RETURNING modulo""", (e['id'],))


def almacen(url: str, e: dict, codigo: str = 'PRINCIPAL') -> str:
    a = ejecutar(url, "INSERT INTO almacen (empresa_id, codigo, nombre, tipo) VALUES (%s,%s,'Almacén principal','propio') RETURNING id::text", (e['id'], codigo))[0][0]
    return ejecutar(url, "INSERT INTO ubicacion (empresa_id, almacen_id, codigo) VALUES (%s,%s,'GENERAL') RETURNING id::text", (e['id'], a))[0][0]


def maestros(url: str, e: dict, activo: bool = True) -> dict:
    """Mercadería (201111 / 691111 / 701111) y suministro (consumo 656101), proveedor, cliente, almacén y el destino de ADM."""
    if activo:
        activar(url, e)
    almacen(url, e)
    ejecutar(url, "UPDATE centro_costo SET cuenta_destino = '941101' WHERE empresa_id = %s AND codigo = 'ADM' RETURNING id", (e['id'],))
    rubro = lambda codigo, cuentas: ejecutar(url, """WITH r AS (INSERT INTO rubro (empresa_id, codigo, nombre, afecta_almacen, metodo_valuacion)
                                                                VALUES (%s,%s,%s,true,'promedio') RETURNING id)
                                                    INSERT INTO rubro_cuenta (empresa_id, rubro_id, cuenta_compra, cuenta_existencia, cuenta_variacion, cuenta_venta,
                                                                              cuenta_costo_venta, cuenta_consumo)
                                                    SELECT %s, id, %s, %s, %s, %s, %s, %s FROM r RETURNING rubro_id::text""",
                                             (e['id'], codigo, codigo, e['id'], *cuentas))[0][0]
    merc = rubro('MERC', ('601111', '201111', '611111', '701111', '691111', None))
    sum_ = rubro('SUM', ('603101', '241101', '612101', None, None, '656101'))
    item = lambda codigo, desc, r: ejecutar(url, """INSERT INTO item (empresa_id, codigo, descripcion, tipo, unidad_base, rubro_id)
                                                   VALUES (%s,%s,%s,'otro','NIU',%s) RETURNING id::text""", (e['id'], codigo, desc, r))[0][0]
    tercero = lambda doc, nombre, cli: ejecutar(url, """INSERT INTO tercero (empresa_id, tipo_documento, numero_documento, nombre, es_cliente, es_proveedor)
                                                       VALUES (%s,'6',%s,%s,%s,%s) RETURNING id::text""", (e['id'], doc, nombre, cli, not cli))[0][0]
    return {'mochila': item('MOC-01', 'Mochila escolar', merc), 'papel': item('PAP-A4', 'Papel bond A4', sum_),
            'proveedor': tercero('20131312955', 'Proveedor S.A.C.', False), 'cliente': tercero('20100047218', 'Cliente S.A.C.', True)}


def objeto(url: str, e: dict, codigo: str = 'PRY-001') -> str:
    return ejecutar(url, """INSERT INTO objeto_costo (empresa_id, tipo_id, codigo, nombre, centro_costo_id)
                           SELECT %s, t.id, %s, 'Auditoría 2026', c.id FROM tipo_objeto_costo t, centro_costo c
                           WHERE t.empresa_id IS NULL AND t.codigo = 'proyecto' AND c.empresa_id = %s AND c.codigo = 'ADM' RETURNING id::text""",
                    (e['id'], codigo, e['id']))[0][0]


def comprar(cliente, t, m, cantidad: str, base: str, numero: str = '1', fecha: str = '2026-11-02', item: str = 'mochila') -> dict:
    return cliente.post('/api/compras', headers={'Authorization': f'Bearer {t}'}, json={
        'tipo': '01', 'proveedor_id': m['proveedor'], 'serie': 'F001', 'numero': numero, 'fecha_emision': fecha,
        'lineas': [{'item_id': m[item], 'cantidad': cantidad, 'base': base, 'almacen': 'PRINCIPAL'}]}).json()


def inventario(cliente, t, fecha: str = '2026-11-30', almacen: str = 'PRINCIPAL') -> dict:
    """Abre la toma de inventario físico del almacén (D-197)."""
    r = cliente.post('/api/almacenes/inventarios', headers={'Authorization': f'Bearer {t}'}, json={'almacen': almacen, 'fecha': fecha})
    assert r.status_code == 201, r.text
    return r.json()
