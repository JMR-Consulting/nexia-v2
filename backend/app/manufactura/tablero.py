"""NEXIA Manufactura: tablero (D-169). OP vigentes con su avance y atraso a una fecha de corte, prendas en proceso por etapa (en planta y en
talleres) y OP liquidadas del rango con buenas, segundas, merma y costo por prenda. Solo lee tablas del núcleo de Manufactura."""
from datetime import date
from decimal import Decimal

from fastapi import APIRouter, Depends, Query

from app.comun.errores import ErrorNegocio
from app.comun.sesion import token_actual
from app.db import transaccion
from app.manufactura import repositorio_tablero as repo
from app.manufactura.router import _abrir

router = APIRouter(prefix='/api/manufactura', tags=['manufactura'])


@router.get('/tablero')
def tablero(desde: date = Query(), hasta: date = Query(), al: date | None = Query(default=None), token: str = Depends(token_actual)):
    if hasta < desde or (hasta - desde).days > 366:
        raise ErrorNegocio(422, 'DATOS', 'el rango va de «desde» a «hasta» y no pasa de un año')
    corte = (al or date.today()).isoformat()
    with transaccion(token) as conn:
        _abrir(conn, date.today().isoformat(), permiso=False)
        vigentes = repo.vigentes(conn, corte)
        liquidadas = repo.liquidadas(conn, desde.isoformat(), hasta.isoformat())
        buenas = sum((x['buenas'] for x in liquidadas), Decimal('0.000'))
        segundas = sum((x['segundas'] for x in liquidadas), Decimal('0.000'))
        merma = sum((x['merma'] for x in liquidadas), Decimal('0.000'))
        costo = sum((x['costo'] for x in liquidadas), Decimal('0.00'))
        salidas = buenas + segundas + merma
        return {'al': corte,
                'resumen': {'vigentes': len(vigentes), 'en_proceso': sum((x['en_proceso'] for x in vigentes), Decimal('0.000')),
                            'atrasadas': sum(1 for x in vigentes if x['dias_atraso'] > 0), 'liquidadas': len(liquidadas), 'buenas': buenas, 'segundas': segundas,
                            'merma': merma, 'segundas_pct': (segundas * 100 / salidas).quantize(Decimal('0.01')) if salidas else None,
                            'merma_pct': (merma * 100 / salidas).quantize(Decimal('0.01')) if salidas else None, 'costo': costo,
                            'costo_unitario': (costo / buenas).quantize(Decimal('0.0001')) if buenas else None},
                'vigentes': vigentes, 'por_etapa': repo.por_etapa(conn), 'liquidadas': liquidadas}
