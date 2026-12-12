"""Tesorería · control de bancarización (D-210).

TUO de la Ley 28194, art. 4: desde S/ 2,000 o US$ 500 la obligación se paga con medios de pago (depósito, giro, transferencia, orden de pago,
tarjeta, cheque no negociable), y el umbral se mide sobre el total de la obligación, no sobre cada cuota. El art. 8 niega, al pago sin medio de
pago, la deducción del gasto o costo y el crédito fiscal. El control lista los comprobantes de ese monto que tienen alguna cancelación desde una
cuenta de caja en el periodo: al proveedor (riesgo propio) y del cliente (informativo)."""
from decimal import Decimal
from typing import Literal

from fastapi import APIRouter, Depends, Query

from app.comun.sesion import token_actual
from app.db import filas, transaccion

router = APIRouter(prefix='/api/tesoreria/controles', tags=['tesoreria'])
UMBRAL = {'PEN': Decimal('2000.00'), 'USD': Decimal('500.00')}


@router.get('/bancarizacion')
def bancarizacion(periodo: str = Query(pattern=r'^[0-9]{4}-(0[1-9]|1[0-2])$'), lado: Literal['cobrar', 'pagar'] | None = None, token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        r = filas(conn, """SELECT d.documento_id::text AS id, d.lado, d.comprobante, t.numero_documento AS ruc, t.nombre AS tercero, d.fecha::text AS fecha, d.moneda, d.total,
                                  sum(m.importe)::numeric(14,2) AS en_efectivo, string_agg(DISTINCT c.codigo, ', ' ORDER BY c.codigo) AS cajas,
                                  min(m.fecha)::text AS primer_pago
                           FROM tes_documento d JOIN tercero t ON t.empresa_id = d.empresa_id AND t.id = d.tercero_id
                           JOIN tes_movimiento m ON m.empresa_id = d.empresa_id AND m.cancelado_id = d.documento_id AND m.concepto = 'cancelacion'
                           JOIN tes_cuenta c ON c.empresa_id = m.empresa_id AND c.id = m.cuenta_id AND c.tipo = 'caja'
                           WHERE d.clase = 'comprobante' AND d.signo = 1 AND to_char(m.fecha, 'YYYY-MM') = :p AND (CAST(:l AS text) IS NULL OR d.lado = :l)
                             AND d.total >= CASE d.moneda WHEN 'USD' THEN 500 ELSE 2000 END
                           GROUP BY d.empresa_id, d.documento_id, d.lado, d.comprobante, t.numero_documento, t.nombre, d.fecha, d.moneda, d.total
                           ORDER BY d.lado DESC, d.fecha, d.comprobante""", p=periodo, l=lado)
        return {'periodo': periodo, 'umbral': {k: format(v, 'f') for k, v in UMBRAL.items()},
                'comprobantes': [{**x, 'riesgo': 'sin deducción del gasto o costo ni crédito fiscal' if x['lado'] == 'pagar' else 'informativo: el riesgo es del cliente'}
                                 for x in r]}
