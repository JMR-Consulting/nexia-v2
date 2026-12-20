"""Utilidad: empresa con el módulo completo de Compras, Almacenes, una mercadería, un servicio y la orden de compra (no son lo que se prueba)."""
from tests.integration.utils import almacenes
from tests.integration.utils.datos import cabecera, ejecutar


def maestros(url: str, e: dict) -> dict:
    """Mercadería con almacén (601111 / 201111 / 611111) y servicio de mantenimiento (639101 con destino ADM); Compras completo (D-235)."""
    m = almacenes.maestros(url, e)
    ejecutar(url, "UPDATE modulo_empresa SET alcance = 'completo' WHERE empresa_id = %s AND modulo = 'compras' RETURNING modulo", (e['id'],))
    srv = ejecutar(url, """WITH r AS (INSERT INTO rubro (empresa_id, codigo, nombre, afecta_almacen, metodo_valuacion) VALUES (%s,'SRV','Servicios',false,'promedio') RETURNING id)
                           INSERT INTO rubro_cuenta (empresa_id, rubro_id, cuenta_compra) SELECT %s, id, '639101' FROM r RETURNING rubro_id::text""", (e['id'], e['id']))[0][0]
    m['servicio'] = ejecutar(url, """INSERT INTO item (empresa_id, codigo, descripcion, tipo, unidad_base, rubro_id)
                                     VALUES (%s,'SRV-MAN','Mantenimiento de máquinas','servicio','ZZ',%s) RETURNING id::text""", (e['id'], srv))[0][0]
    return m


ORDEN = {'fecha': '2026-11-02', 'entrega': '2026-11-10', 'condicion_pago': 'Crédito 30 días', 'almacen': 'PRINCIPAL', 'observacion': 'Pedido de campaña escolar'}


def emitir(cliente, t: str, m: dict, **cambios) -> dict:
    cuerpo = {'proveedor_id': m['proveedor'], **ORDEN, 'lineas': [{'item_id': m['mochila'], 'cantidad': '100', 'precio': '25.50'},
                                                                  {'item_id': m['servicio'], 'cantidad': '1', 'precio': '400.00', 'centro_costo': 'ADM'}], **cambios}
    r = cliente.post('/api/compras/ordenes', headers=cabecera(t), json=cuerpo)
    assert r.status_code == 201, r.text
    return r.json()


def recibir(cliente, t: str, orden_id: str, cantidad: str = '60', guia: str = 'T001-501', fecha: str = '2026-11-05', **cambios) -> dict:
    r = cliente.post(f'/api/compras/ordenes/{orden_id}/recepciones', headers=cabecera(t),
                     json={'fecha': fecha, 'guia': guia, 'lineas': [{'linea': 1, 'cantidad': cantidad}], **cambios})
    assert r.status_code == 201, r.text
    return r.json()


def facturar(cliente, t: str, m: dict, orden_id: str, lineas: list[dict], numero: str = '801', **cambios):
    return cliente.post('/api/compras', headers=cabecera(t), json={'tipo': '01', 'proveedor_id': m['proveedor'], 'serie': 'F001', 'numero': numero,
                                                                  'fecha_emision': '2026-11-08', 'orden_id': orden_id, 'lineas': lineas, **cambios})
