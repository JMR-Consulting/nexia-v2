"""Utilidad: factura de compra pagada con retención del IGV (3 %), que Tesorería informa a Ventas para el comprobante de retención.
Es preparación: las pruebas del comprobante de retención no prueban el pago."""
from tests.integration.utils.datos import cabecera


def pago_con_retencion(cliente, t: str, m: dict, cuenta_id: str, numero: str = '123', fecha: str = '2026-11-30', retencion: str = '35.40',
                       proveedor: str | None = None) -> dict:
    """Factura F001-numero por S/ 1,180 (m: maestros de compras) pagada con la retención; devuelve el pago de Tesorería."""
    f = cliente.post('/api/compras', headers=cabecera(t), json={'tipo': '01', 'proveedor_id': proveedor or m['proveedor'], 'serie': 'F001', 'numero': numero,
                                                                'fecha_emision': '2026-11-10', 'lineas': [{'item_id': m['servicio'], 'cantidad': '1', 'base': '1000.00', 'centro_costo': 'ADM'}]})
    assert f.status_code == 201, f.text
    importe = format(1180 - float(retencion), '.2f')
    r = cliente.post('/api/tesoreria/pagos', headers=cabecera(t), json={'cuenta_id': cuenta_id, 'documento_id': f.json()['id'], 'fecha': fecha, 'importe': importe,
                                                                        'retencion': retencion})
    assert r.status_code == 201, r.text
    return r.json()
