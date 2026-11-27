"""Utilidad: maestros mínimos para registrar compras (no son lo que se prueba): rubros con sus cuentas, ítems, proveedor
y la cuenta de destino del centro ADM."""
from tests.integration.utils.datos import ejecutar


def maestros(url: str, e: dict, ruc: str = '20131312955') -> dict:
    srv = ejecutar(url, "INSERT INTO rubro (empresa_id, codigo, nombre, afecta_almacen, metodo_valuacion) VALUES (%s,'SRV','Servicios',false,'promedio') RETURNING id::text", (e['id'],))[0][0]
    ase = ejecutar(url, "INSERT INTO rubro (empresa_id, codigo, nombre, afecta_almacen, metodo_valuacion) VALUES (%s,'ASE','Asesoría',false,'promedio') RETURNING id::text", (e['id'],))[0][0]
    mp = ejecutar(url, "INSERT INTO rubro (empresa_id, codigo, nombre, afecta_almacen, metodo_valuacion) VALUES (%s,'MP','Materias primas',true,'promedio') RETURNING id::text", (e['id'],))[0][0]
    ejecutar(url, "INSERT INTO rubro_cuenta (empresa_id, rubro_id, cuenta_compra) VALUES (%s,%s,'639101'), (%s,%s,'632101')", (e['id'], srv, e['id'], ase))
    ejecutar(url, "INSERT INTO rubro_cuenta (empresa_id, rubro_id, cuenta_compra, cuenta_existencia, cuenta_variacion) VALUES (%s,%s,'602101','241101','612101')", (e['id'], mp))
    item = lambda codigo, desc, tipo, unidad, rubro: ejecutar(url, """INSERT INTO item (empresa_id, codigo, descripcion, tipo, unidad_base, rubro_id)
                                                                     VALUES (%s,%s,%s,%s,%s,%s) RETURNING id::text""", (e['id'], codigo, desc, tipo, unidad, rubro))[0][0]
    ejecutar(url, "UPDATE centro_costo SET cuenta_destino = '941101' WHERE empresa_id = %s AND codigo = 'ADM'", (e['id'],))
    proveedor = ejecutar(url, "INSERT INTO tercero (empresa_id, tipo_documento, numero_documento, nombre, es_proveedor) VALUES (%s,'6',%s,'Proveedor S.A.C.',true) RETURNING id::text",
                         (e['id'], ruc))[0][0]
    return {'servicio': item('SRV-LIM', 'Servicio de limpieza', 'servicio', 'ZZ', srv), 'asesoria': item('SRV-ASE', 'Asesoría legal', 'servicio', 'ZZ', ase),
            'hilo': item('HIL-30', 'Hilo 30/1', 'hilo', 'KGM', mp), 'proveedor': proveedor}


def lineas_asiento(url: str, asiento_id: str) -> list[tuple]:
    return ejecutar(url, """SELECT c.codigo, l.cargo::text, l.abono::text, cc.codigo FROM asiento_linea l JOIN cuenta c ON c.id = l.cuenta_id
                            LEFT JOIN centro_costo cc ON cc.id = l.centro_costo_id WHERE l.asiento_id = %s ORDER BY l.orden""", (asiento_id,))
