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
