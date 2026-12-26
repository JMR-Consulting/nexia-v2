"""Utilidad: registrar un asiento manual cuadrado (preparación de pruebas que no prueban el registro en sí)."""
from tests.integration.utils.datos import cabecera, ejecutar


def asiento(cliente, token, fecha='2026-11-10', cargo='104101', abono='501101', importe='1000.00', glosa='Asiento de prueba', cc=None):
    r = cliente.post('/api/contabilidad/asientos', headers=cabecera(token),
                     json={'fecha': fecha, 'glosa': glosa, 'lineas': [{'cuenta': cargo, 'cargo': importe, **({'centro_costo': cc} if cc else {})}, {'cuenta': abono, 'abono': importe}]})
    assert r.status_code == 201, r.text
    return r.json()


def lineas_por_tipo(url: str, empresa_id: str, tipo: str) -> list[tuple]:
    """Líneas de los asientos de los documentos de un tipo: cuenta, cargo, abono y el código del objeto de costo si es su anexo."""
    return ejecutar(url, """SELECT c.codigo, l.cargo::text, l.abono::text, o.codigo FROM asiento_linea l JOIN asiento a ON a.id = l.asiento_id
                            JOIN documento d ON d.id = a.documento_id JOIN tipo_documento t ON t.id = d.tipo_documento_id
                            JOIN cuenta c ON c.id = l.cuenta_id LEFT JOIN objeto_costo o ON o.id = l.anexo_id AND l.anexo_tipo = 'objeto_costo'
                            WHERE a.empresa_id = %s AND t.codigo = %s ORDER BY a.fecha, l.orden""", (empresa_id, tipo))


def balance_simple(cliente, url: str, t: str, empresa_id: str) -> dict:
    """D-249: factura al crédito a un cliente con RUC (cargo 121201, abono 401111 y 701111), gasto pagado desde el banco con sobregiro
    (633101 contra 104101) y aporte de capital a caja (101101 contra 501101). Devuelve el cliente y los asientos."""
    cliente_id = ejecutar(url, """INSERT INTO tercero (empresa_id, tipo_documento, numero_documento, nombre, es_cliente)
                                  VALUES (%s, '6', '20512345671', 'Cliente Uno S.A.C.', true) RETURNING id::text""", (empresa_id,))[0][0]
    r = cliente.post('/api/contabilidad/asientos', headers=cabecera(t), json={'fecha': '2026-11-05', 'glosa': 'Venta al crédito', 'lineas': [
        {'cuenta': '121201', 'cargo': '1180.00', 'anexo_tipo': 'tercero', 'anexo_id': cliente_id}, {'cuenta': '401111', 'abono': '180.00'},
        {'cuenta': '701111', 'abono': '1000.00', 'anexo_tipo': 'tercero', 'anexo_id': cliente_id}]})
    assert r.status_code == 201, r.text
    venta = r.json()
    gasto = asiento(cliente, t, fecha='2026-11-20', cargo='633101', abono='104101', importe='300.00', glosa='Servicio de mantenimiento', cc='PRO')
    capital = asiento(cliente, t, fecha='2026-11-25', cargo='101101', abono='501101', importe='500.00', glosa='Aporte de capital')
    return {'cliente_id': cliente_id, 'venta': venta, 'gasto': gasto, 'capital': capital}


def saldos_segunda_parte(cliente, url: str, t: str, empresa_id: str, cliente_id: str) -> dict:
    """D-254, después de balance_simple: inversión en acciones de un emisor (301101 contra caja, S/ 2,000), provisión de cobranza dudosa
    del cliente (633101 contra 191101, S/ 100) y diferidos (371101 contra 494301, S/ 80), todos al 28/11/2026."""
    for c, n in (('301101', 'Acciones de subsidiarias al costo'), ('371101', 'Impuesto a la renta diferido activo')):
        r = cliente.post('/api/contabilidad/cuentas', headers=cabecera(t), json={'codigo': c, 'nombre': n, 'naturaleza': 'deudora'})
        assert r.status_code == 201, r.text
    emisor = ejecutar(url, """INSERT INTO tercero (empresa_id, tipo_documento, numero_documento, nombre, es_proveedor)
                              VALUES (%s, '6', '20100047218', 'Emisora S.A.A.', true) RETURNING id::text""", (empresa_id,))[0][0]
    ids = []
    for glosa, lineas in (('Compra de acciones', [{'cuenta': '301101', 'cargo': '2000.00', 'anexo_tipo': 'tercero', 'anexo_id': emisor}, {'cuenta': '101101', 'abono': '2000.00'}]),
                          ('Provisión de cobranza dudosa', [{'cuenta': '633101', 'cargo': '100.00', 'centro_costo': 'PRO'},
                                                            {'cuenta': '191101', 'abono': '100.00', 'anexo_tipo': 'tercero', 'anexo_id': cliente_id}]),
                          ('Impuesto diferido', [{'cuenta': '371101', 'cargo': '80.00'}, {'cuenta': '494301', 'abono': '80.00'}])):
        r = cliente.post('/api/contabilidad/asientos', headers=cabecera(t), json={'fecha': '2026-11-28', 'glosa': glosa, 'lineas': lineas})
        assert r.status_code == 201, r.text
        ids.append(r.json()['id'])
    return {'emisor_id': emisor, 'inversion': ids[0], 'provision': ids[1], 'diferido': ids[2]}
