"""Controles cruzados entre módulos (D-187). La plataforma junta lo que cada módulo informa de sus propias tablas; ningún módulo lee las
del otro (D-013).

Cartera contra contabilidad (hallazgo 3 de la Prueba 2): a una fecha de corte, el saldo de la cartera de Tesorería por tercero, lado y
moneda debe ser el saldo de las cuentas 12 (por cobrar) y 42 (por pagar) con el anexo de ese tercero, en la moneda del comprobante.
Una diferencia señala un asiento manual en la 12 o la 42 sin cartera, un comprobante que no llegó a Tesorería o un cobro o pago
registrado solo en uno de los dos."""
from datetime import date
from decimal import Decimal

from fastapi import APIRouter, Depends, Query

from app.comun.errores import ErrorNegocio
from app.comun.sesion import token_actual
from app.contabilidad import repositorio as contabilidad
from app.db import filas, transaccion
from app.plataforma import eventos
from app.tesoreria import repositorio as tesoreria

router = APIRouter(prefix='/api/controles', tags=['plataforma'])


@router.get('/cartera')
def cartera(fecha: date = Query(), solo_diferencias: bool = Query(default=False), token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        f = fecha.isoformat()
        for m, nombre in (('tesoreria', 'Tesorería'), ('contabilidad', 'Contabilidad')):
            if not eventos.habilitado(conn, m, f):
                raise ErrorNegocio(409, 'MODULO', f'el control compara la cartera con las cuentas 12 y 42: la empresa no tiene contratado el módulo {nombre}')
        cero = Decimal('0.00')
        filas_ = {}
        for r in tesoreria.saldos_cartera(conn, f):
            filas_.setdefault((r['tercero_id'], r['lado'], r['moneda']), {'cartera': cero, 'contabilidad': cero})['cartera'] = r['saldo']
        for r in contabilidad.saldos_por_tercero(conn, f):
            filas_.setdefault((r['tercero_id'], r['lado'], r['moneda']), {'cartera': cero, 'contabilidad': cero})['contabilidad'] = r['saldo']
        nombres = {x['id']: x for x in filas(conn, 'SELECT id::text AS id, numero_documento, nombre FROM tercero WHERE id = ANY(CAST(:i AS uuid[]))',
                                              i=sorted({k[0] for k in filas_}))}
        lineas = []
        for (t, lado, moneda), v in filas_.items():
            dif = v['cartera'] - v['contabilidad']
            if (v['cartera'] or v['contabilidad']) and (dif or not solo_diferencias):
                lineas.append({'tercero_documento': nombres[t]['numero_documento'], 'tercero': nombres[t]['nombre'], 'lado': lado, 'cuenta': '12' if lado == 'cobrar' else '42',
                               'moneda': moneda, 'cartera': v['cartera'], 'contabilidad': v['contabilidad'], 'diferencia': dif})
        lineas.sort(key=lambda x: (x['lado'], x['moneda'], -abs(x['diferencia']), x['tercero']))
        return {'fecha': f, 'diferencias': sum(1 for x in lineas if x['diferencia']), 'lineas': lineas}
