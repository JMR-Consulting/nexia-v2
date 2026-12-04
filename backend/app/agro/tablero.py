"""NEXIA Agroexportación A.7: tablero (D-186). Por periodo: kilos recibidos por producto y origen con lo aceptado y rechazado; órdenes de
proceso cerradas con rendimiento, descarte, merma y costo por kilo exportable; cajas por presentación con su costo por caja; y contenedores
despachados. El margen por embarque necesita la venta, que es de Ventas y Comercial: no se lee aquí (D-013)."""
from datetime import date

from fastapi import APIRouter, Depends, Query

from app.agro import repositorio_tablero as repo
from app.agro.router import _abrir
from app.comun.errores import ErrorNegocio
from app.comun.sesion import token_actual
from app.db import transaccion

router = APIRouter(prefix='/api/agro', tags=['agro'])


@router.get('/tablero')
def tablero(desde: date = Query(), hasta: date = Query(), token: str = Depends(token_actual)):
    if hasta < desde:
        raise ErrorNegocio(422, 'DATOS', 'el periodo termina antes de empezar')
    with transaccion(token) as conn:
        _abrir(conn, date.today().isoformat(), None)
        d, h = desde.isoformat(), hasta.isoformat()
        return {'desde': d, 'hasta': h, 'recepcion': repo.recepcion(conn, d, h), 'procesos': repo.procesos(conn, d, h), 'cajas': repo.cajas(conn, d, h),
                'despachos': repo.despachos(conn, d, h)}
