"""Utilidad: maestros mínimos para registrar ventas (no son lo que se prueba): rubros con su cuenta de venta, ítems y cliente."""
from tests.integration.utils.datos import ejecutar


def maestros(url: str, e: dict, ruc: str = '20131312955') -> dict:
    rubro = lambda codigo, nombre, cuenta: ejecutar(url, """WITH r AS (INSERT INTO rubro (empresa_id, codigo, nombre, afecta_almacen, metodo_valuacion)
                                                                     VALUES (%s,%s,%s,false,'promedio') RETURNING id)
                                                         INSERT INTO rubro_cuenta (empresa_id, rubro_id, cuenta_venta) SELECT %s, id, %s FROM r
                                                         RETURNING rubro_id::text""", (e['id'], codigo, nombre, e['id'], cuenta))[0][0]
    pt, srv = rubro('PT', 'Prendas', '702111'), rubro('SRV', 'Servicios', '704101')
    sin = ejecutar(url, "INSERT INTO rubro (empresa_id, codigo, nombre, afecta_almacen, metodo_valuacion) VALUES (%s,'OTR','Otros',false,'promedio') RETURNING id::text",
                   (e['id'],))[0][0]
    item = lambda codigo, desc, tipo, unidad, r: ejecutar(url, """INSERT INTO item (empresa_id, codigo, descripcion, tipo, unidad_base, rubro_id)
                                                                 VALUES (%s,%s,%s,%s,%s,%s) RETURNING id::text""", (e['id'], codigo, desc, tipo, unidad, r))[0][0]
    cliente = ejecutar(url, "INSERT INTO tercero (empresa_id, tipo_documento, numero_documento, nombre, es_cliente) VALUES (%s,'6',%s,'Cliente S.A.C.',true) RETURNING id::text",
                       (e['id'], ruc))[0][0]
    return {'polo': item('POL-01', 'Polo de algodón', 'prenda', 'NIU', pt), 'servicio': item('SRV-COS', 'Servicio de confección', 'servicio', 'ZZ', srv),
            'otro': item('OTR-01', 'Otro sin cuenta', 'otro', 'NIU', sin), 'cliente': cliente}
