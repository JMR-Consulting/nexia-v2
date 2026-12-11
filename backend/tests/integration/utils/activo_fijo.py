"""Datos de prueba del módulo Activo fijo (D-205). La edición Contable lo trae; las clases de referencia (TER, EDI, MAQ, VEH, MUE, CMP, EQD)
vienen con la empresa."""
from tests.integration.utils.datos import cabecera

CAMION = {'codigo': 'VEH-001', 'descripcion': 'Camión Volvo FH 460', 'clase': 'VEH', 'marca': 'Volvo', 'modelo': 'FH 460', 'placa': 'ABC-123',
          'centro_costo': 'PRO', 'comprobante': 'F001-4512', 'adquisicion': '2026-01-15', 'costo': '360000.00', 'residual': '60000.00'}


def activo(cliente_http, t: str, **cambios) -> dict:
    """Registra un bien; por defecto el camión VEH-001 (S/ 360,000, residual 60,000, en uso desde el 15/01/2026, línea recta en 60 meses y 20 %
    tributario de su clase, depreciación a Producción)."""
    r = cliente_http.post('/api/activo-fijo/activos', json={**CAMION, **cambios}, headers=cabecera(t))
    assert r.status_code == 201, r.text
    return r.json()


def depreciar(cliente_http, t: str, periodo: str) -> dict:
    r = cliente_http.post('/api/activo-fijo/depreciaciones', json={'periodo': periodo}, headers=cabecera(t))
    assert r.status_code == 201, r.text
    return r.json()


def asiento(url: str, doc: str, tipo: str = 'activo_fijo.depreciacion') -> str:
    from tests.integration.utils.datos import ejecutar
    return ejecutar(url, """SELECT a.id::text FROM asiento a JOIN evento v ON v.empresa_id = a.empresa_id AND v.id = a.evento_id
                            WHERE v.documento_id = %s AND v.tipo = %s""", (doc, tipo))[0][0]
