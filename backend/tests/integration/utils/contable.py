"""Utilidad: registrar un asiento manual cuadrado (preparación de pruebas que no prueban el registro en sí)."""
from tests.integration.utils.datos import cabecera


def asiento(cliente, token, fecha='2026-11-10', cargo='104101', abono='501101', importe='1000.00', glosa='Asiento de prueba', cc=None):
    r = cliente.post('/api/contabilidad/asientos', headers=cabecera(token),
                     json={'fecha': fecha, 'glosa': glosa, 'lineas': [{'cuenta': cargo, 'cargo': importe, **({'centro_costo': cc} if cc else {})}, {'cuenta': abono, 'abono': importe}]})
    assert r.status_code == 201, r.text
    return r.json()
