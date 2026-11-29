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
