"""Mis vencimientos (D-230, Pablo 19/12): toda empresa ve las fechas de sus declaraciones mensuales según el cronograma de SUNAT por el último
dígito de su RUC, sin contratar Estudio contable. Es el calendario de plazos; si la declaración ya se presentó lo lleva Estudio para su cartera."""
from datetime import date
from typing import Literal

from fastapi import APIRouter, Depends, Query

from app.comun.cronograma import ANEXO, OBLIGACION, grupo, plazo
from app.comun.sesion import token_actual
from app.contabilidad import repositorio_vencimientos as repo
from app.contabilidad.expedientes import _abrir
from app.db import transaccion

router = APIRouter(prefix='/api/contabilidad', tags=['contabilidad'])


@router.get('/vencimientos')
def vencimientos(anio: int = Query(ge=2020, le=2100), buen_contribuyente: bool = False,
                 obligacion: list[Literal['igv_renta', 'plame', 'registros']] = Query(default=['igv_renta', 'plame', 'registros']),
                 al: date | None = Query(default=None, description='fecha a la que se mide el plazo; por defecto hoy'), token: str = Depends(token_actual)):
    """Vencimiento de cada obligación mensual del ejercicio para el RUC de la empresa, con el estado del plazo a la fecha."""
    with transaccion(token) as conn:
        _abrir(conn)
        ruc = repo.ruc_empresa(conn)
        g = grupo(ruc, buen_contribuyente)
        periodos = [f'{anio}-{m:02d}' for m in range(1, 13)]
        venc, hoy = repo.vencimientos(conn, periodos, g), al or date.today()
        return {'ruc': ruc, 'grupo': g, 'vencimientos': [
            {'periodo': p, 'obligacion': o, 'nombre': OBLIGACION[o], 'anexo': ANEXO[o],
             'vence': venc[(ANEXO[o], p)].isoformat() if (ANEXO[o], p) in venc else None, 'plazo': plazo(venc.get((ANEXO[o], p)), hoy)}
            for p in periodos for o in OBLIGACION if o in obligacion]}
