"""Utilidad: empresa con el módulo Confección activo y maestros mínimos del taller (no son lo que se prueba)."""
from tests.integration.utils import planillas
from tests.integration.utils.datos import ejecutar


def activar(url: str, e: dict) -> None:
    ejecutar(url, """INSERT INTO modulo_empresa (empresa_id, modulo, edicion, estado, fecha_corte, vigencia)
                     VALUES (%s, 'confeccion', 'confeccion', 'activo', '2026-01-01', daterange('2026-01-01', NULL)) RETURNING modulo""", (e['id'],))


def operacion(url: str, e: dict, codigo: str, nombre: str, maquina: str = 'recta', minutos: str = '0.500', tarifa: str = '0.0800') -> str:
    return ejecutar(url, """INSERT INTO conf_operacion (empresa_id, codigo, nombre, maquina, minutos, tarifa) VALUES (%s,%s,%s,%s,%s,%s) RETURNING id::text""",
                    (e['id'], codigo, nombre, maquina, minutos, tarifa))[0][0]


def linea(url: str, e: dict, codigo: str = 'L1', sistema: str = 'linea') -> str:
    return ejecutar(url, """INSERT INTO conf_linea (empresa_id, codigo, nombre, sistema, ficha)
                         SELECT %s, %s, 'Línea 1', %s, coalesce(max(ficha), 9000) + 1 FROM conf_linea WHERE empresa_id = %s RETURNING id::text""",
                    (e['id'], codigo, sistema, e['id']))[0][0]


def operario(url: str, e: dict, ficha: int, nombre: str, pago: str = 'destajo', linea_id: str | None = None, dni: str | None = None,
             modalidad: str = 'planilla', ruc: str | None = None) -> str:
    """Operario del taller; el que cobra a destajo lleva DNI (Tesorería le paga a su nombre, D-130) salvo que se indique otro."""
    dni = dni or (f'4{ficha:07d}' if pago == 'destajo' else None)
    return ejecutar(url, """INSERT INTO conf_operario (empresa_id, ficha, codigo, nombre, pago, jornal, linea_id, dni, modalidad, ruc)
                            VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s) RETURNING id::text""",
                    (e['id'], ficha, f'O{ficha}', nombre, pago, '70' if pago == 'jornal' else None, linea_id, dni, modalidad, ruc))[0][0]


def modelo(url: str, e: dict, codigo: str, operaciones: list[str]) -> str:
    m = ejecutar(url, "INSERT INTO conf_modelo (empresa_id, codigo, nombre, tallas) VALUES (%s,%s,'Polo básico','{S,M,L}') RETURNING id::text", (e['id'], codigo))[0][0]
    for n, o in enumerate(operaciones, 1):
        ejecutar(url, """INSERT INTO conf_modelo_operacion (empresa_id, modelo_id, secuencia, operacion_id, minutos, tarifa)
                         SELECT %s, %s, %s, id, minutos, tarifa FROM conf_operacion WHERE id = %s RETURNING secuencia""", (e['id'], m, n, o))
    return m


def parametros(url: str, e: dict, costo_minuto: str = '0.2500', eficiencia: str = '80', margen: str = '20') -> None:
    ejecutar(url, "INSERT INTO conf_parametro (empresa_id, costo_minuto, eficiencia, margen) VALUES (%s,%s,%s,%s) RETURNING empresa_id",
             (e['id'], costo_minuto, eficiencia, margen))


def cliente(url: str, e: dict, ruc: str = '20100047218') -> str:
    return ejecutar(url, "INSERT INTO tercero (empresa_id, tipo_documento, numero_documento, nombre, es_cliente) VALUES (%s,'6',%s,'Exportadora S.A.C.',true) RETURNING id::text",
                    (e['id'], ruc))[0][0]


def polo(url: str, e: dict) -> str:
    """Modelo de 2 operaciones: 3.200 minutos y S/ 0.4500 de destajo por prenda; tallas S, M y L."""
    return modelo(url, e, 'POLO-B01', [operacion(url, e, 'OP1', 'Cerrar costados', minutos='2.000', tarifa='0.3000'),
                                         operacion(url, e, 'OP2', 'Pegar cuello', minutos='1.200', tarifa='0.1500')])


def avio(url: str, e: dict, codigo: str, descripcion: str, tipo: str = 'avio') -> str:
    """Ítem de hilo o avío del cliente (material ajeno: rubro sin almacén)."""
    r = ejecutar(url, """INSERT INTO rubro (empresa_id, codigo, nombre, afecta_almacen, metodo_valuacion) VALUES (%s,'AJENO','Material del cliente',false,'promedio')
                         ON CONFLICT (empresa_id, codigo) DO UPDATE SET nombre = EXCLUDED.nombre RETURNING id::text""", (e['id'],))[0][0]
    return ejecutar(url, "INSERT INTO item (empresa_id, codigo, descripcion, tipo, unidad_base, rubro_id) VALUES (%s,%s,%s,%s,'NIU',%s) RETURNING id::text",
                    (e['id'], codigo, descripcion, tipo, r))[0][0]


def orden(cliente, url: str, e: dict, t: str) -> dict:
    """Orden OSC de 1,000 polos POLO-B01: NEGRO S 300, NEGRO M 500, BLANCO L 200; hilo 1 cono cada 50 prendas (+5 %) y 3 botones por prenda."""
    parametros(url, e)
    m = polo(url, e)
    hilo, boton = avio(url, e, 'HIL-NEG', 'Hilo poliéster negro 40/2', 'hilo'), avio(url, e, 'BOT-18', 'Botón 18L')
    ejecutar(url, "INSERT INTO conf_modelo_avio (empresa_id, modelo_id, item_id, consumo, merma) VALUES (%s,%s,%s,0.02,5),(%s,%s,%s,3,0) RETURNING item_id",
             (e['id'], m, hilo, e['id'], m, boton))
    o = cliente.post('/api/confeccion/ordenes', headers={'Authorization': f'Bearer {t}'}, json={
        'cliente_id': cliente_(url, e), 'modelo_id': m, 'precio': '1.3000', 'fecha_recepcion': '2026-11-28', 'fecha_entrega': '2026-12-12',
        'lineas': [{'color': 'NEGRO', 'talla': 'S', 'cantidad': 300}, {'color': 'NEGRO', 'talla': 'M', 'cantidad': 500}, {'color': 'BLANCO', 'talla': 'L', 'cantidad': 200}]}).json()
    return {**o, 'hilo': hilo, 'boton': boton}


cliente_ = cliente


def recibida(cliente, url: str, e: dict, t: str, sistema: str = 'linea') -> dict:
    """Orden OSC-1 (ver orden) con la guía EG01-1: paquete 1 NEGRO S 25 (1 fallado), 2 NEGRO M 25, 3 BLANCO L 25. Ruta: tramo 1 cerrar
    costados (2.000 min, S/ 0.3000) y tramo 2 pegar cuello (1.200 min, S/ 0.1500) en línea; un solo tramo si es prenda completa o modular."""
    o = orden(cliente, url, e, t)
    h = {'Authorization': f'Bearer {t}'}
    cliente.post(f"/api/confeccion/ordenes/{o['id']}/recepciones", headers=h, json={'guia': 'EG01-1', 'fecha': '2026-11-29', 'paquetes': [
        {'color': 'NEGRO', 'talla': 'S', 'cantidad_guia': 25, 'recibidas': 25, 'falladas': 1}, {'color': 'NEGRO', 'talla': 'M', 'cantidad_guia': 25, 'recibidas': 25},
        {'color': 'BLANCO', 'talla': 'L', 'cantidad_guia': 25, 'recibidas': 25}]})
    if sistema != 'linea':
        cliente.put(f"/api/confeccion/ordenes/{o['id']}/tramos", headers=h, json={'sistema': sistema})
    return o


def con_cupones(cliente, url: str, e: dict, t: str, cargas: str = '50') -> dict:
    """Orden recibida (ver recibida) con cargas sociales al %; Ana (ficha 1, destajo) cobra el tramo 1 de los paquetes 1 (24) y 2 (25):
    49 prendas, 98 minutos y S/ 14.70 de destajo; Rosa (ficha 3, jornal) cobra el tramo 2 del paquete 1, que no es mano de obra directa."""
    o = recibida(cliente, url, e, t)
    ejecutar(url, "UPDATE conf_parametro SET cargas = %s WHERE empresa_id = %s RETURNING 1", (cargas, e['id']))
    operario(url, e, 1, 'Ana')
    operario(url, e, 3, 'Rosa', pago='jornal')
    h = {'Authorization': f'Bearer {t}'}
    for ficha, codigo in ((1, '0001001015'), (1, '0001002013'), (3, '0001001023')):
        cliente.post('/api/confeccion/cupones', headers=h, json={'ficha': ficha, 'codigo': codigo, 'fecha': '2026-11-20'})
    return o


def aprobada(cliente, url: str, e: dict, t: str) -> dict:
    """Orden con cupones (ver con_cupones) y auditoría del cliente aprobada: 74 prendas útiles (NEGRO S 24, NEGRO M 25, BLANCO L 25)."""
    o = con_cupones(cliente, url, e, t)
    cliente.post(f"/api/confeccion/ordenes/{o['id']}/auditorias", headers={'Authorization': f'Bearer {t}'},
                 json={'fecha': '2026-11-25', 'auditor': 'María Torres', 'muestra': 20, 'resultado': 'aprobada'})
    return o


def facturada(cliente, url: str, e: dict, t: str) -> dict:
    """Orden aprobada (ver aprobada) con sus 74 prendas despachadas, la factura F001-1 del servicio registrada en Ventas y vinculada."""
    from tests.integration.utils import ventas
    h = {'Authorization': f'Bearer {t}'}
    o = aprobada(cliente, url, e, t)
    cliente.post(f"/api/confeccion/ordenes/{o['id']}/salidas", headers=h, json={'guia': 'T001-10', 'emisor': 'taller', 'fecha': '2026-11-27', 'lineas': [
        {'color': 'NEGRO', 'talla': 'S', 'cantidad': 24}, {'color': 'NEGRO', 'talla': 'M', 'cantidad': 25}, {'color': 'BLANCO', 'talla': 'L', 'cantidad': 25}]})
    f = cliente.post('/api/ventas', headers=h, json={'tipo': '01', 'cliente_id': o['cliente_id'], 'serie': 'F001', 'numero': '1', 'fecha_emision': '2026-11-28',
                     'lineas': [{'item_id': ventas.maestros(url, e)['servicio'], 'descripcion': 'Servicio de confección', 'cantidad': '74', 'base': '96.20'}]}).json()
    cliente.post(f"/api/confeccion/ordenes/{o['id']}/facturas", headers=h, json={'documento_id': f['id'], 'prendas': 74})
    return o


def destajo_cerrado(cliente, url: str, e: dict, t: str, modalidad: str = 'planilla', ruc: str | None = None, centro: str | None = 'ADM') -> dict:
    """Planilla de destajo PLD-1 (16 al 21/11) cerrada con Ana (ficha 1, DNI 40000001) en la modalidad dada: 2 cupones, S/ 14.70 de servicio
    y de neto (ver con_cupones). El centro de costo del 639101 queda en los parámetros del taller."""
    con_cupones(cliente, url, e, t)
    ejecutar(url, 'UPDATE conf_operario SET modalidad = %s, ruc = %s WHERE empresa_id = %s AND ficha = 1 RETURNING id', (modalidad, ruc, e['id']))
    ejecutar(url, 'UPDATE conf_parametro SET centro_costo = %s WHERE empresa_id = %s RETURNING 1', (centro, e['id']))
    if modalidad in ('planilla', 'domicilio'):
        con_planillas(url, e)
    return cliente.post('/api/confeccion/planillas', headers={'Authorization': f'Bearer {t}'}, json={'desde': '2026-11-16', 'hasta': '2026-11-21'}).json()


def con_planillas(url: str, e: dict) -> None:
    """P-111: el destajo de planilla o a domicilio se cierra con Planillas activo; cada operario a destajo con DNI tiene su contrato a destajo."""
    planillas.activar(url, e)
    for dni, nombre, modalidad in ejecutar(url, """SELECT dni, nombre, modalidad FROM conf_operario WHERE empresa_id = %s AND pago = 'destajo'
                                                   AND modalidad IN ('planilla', 'domicilio') AND dni IS NOT NULL ORDER BY ficha""", (e['id'],)):
        planillas.contrato(url, e, dni, nombre, remuneracion='0', pago='domicilio' if modalidad == 'domicilio' else 'destajo')
