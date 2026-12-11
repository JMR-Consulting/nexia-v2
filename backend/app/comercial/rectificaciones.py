"""NEXIA Comercial y exportación (D-201): control de la rectificación de la DAM por notas de crédito y débito de exportación.

Ventas avisa cada nota sobre una factura de exportación ligada a un embarque (D-195); Comercial la anota con un plazo interno y Exportaciones
deja constancia de cuándo pidió la rectificación al agente de aduana y cuándo Aduanas la aceptó. Una nota sin rectificar es la causa de las
multas de SUNAT por el valor de la DAM distinto del facturado."""
from datetime import date

from fastapi import APIRouter, Depends, Path, Query
from pydantic import BaseModel, ConfigDict, Field
from typing import Literal

from app.comercial import repositorio as repo
from app.comercial.router import UUID_RE, _abrir
from app.comun.errores import ErrorNegocio
from app.comun.sesion import token_actual
from app.db import transaccion

router = APIRouter(prefix='/api/comercial', tags=['comercial'])
ESTADOS = {'abiertas': ('pendiente', 'solicitada'), 'pendiente': ('pendiente',), 'solicitada': ('solicitada',), 'rectificada': ('rectificada',),
           'todas': ('pendiente', 'solicitada', 'rectificada')}


class Avance(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)
    estado: Literal['solicitada', 'rectificada']
    fecha: date
    expediente: str | None = Field(default=None, min_length=3, max_length=40)


def _con_plazo(r: dict, corte: date) -> dict:
    abierta = r['estado'] != 'rectificada'
    return {**r, 'dias': (corte - date.fromisoformat(r['fecha'])).days if abierta else None,
            'vencida': abierta and corte > date.fromisoformat(r['limite'])}


@router.get('/rectificaciones-dam')
def listar(estado: Literal['abiertas', 'pendiente', 'solicitada', 'rectificada', 'todas'] = Query(default='abiertas'), al: date | None = Query(default=None),
           token: str = Depends(token_actual)):
    corte = al or date.today()
    with transaccion(token) as conn:
        _abrir(conn, corte.isoformat(), permiso=False)
        notas = [_con_plazo(r, corte) for r in repo.rectificaciones(conn, ESTADOS[estado])]
        return {'resumen': {'notas': len(notas), 'pendientes': sum(1 for x in notas if x['estado'] == 'pendiente'),
                            'solicitadas': sum(1 for x in notas if x['estado'] == 'solicitada'), 'vencidas': sum(1 for x in notas if x['vencida'])},
                'notas': notas}


@router.put('/rectificaciones-dam/{nota_id}')
def avanzar(d: Avance, nota_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    """pendiente → solicitada (con la fecha en que Exportaciones la pidió) → rectificada (con la fecha en que Aduanas la aceptó).
    Si la rectificación se hizo sin solicitud previa registrada, pasa de pendiente a rectificada."""
    with transaccion(token) as conn:
        _abrir(conn, d.fecha.isoformat())
        r = repo.rectificacion(conn, nota_id)
        if r is None:
            raise ErrorNegocio(404, 'NO_EXISTE', 'nota de exportación inexistente')
        if r['estado'] == 'rectificada' or (d.estado == 'solicitada' and r['estado'] != 'pendiente'):
            raise ErrorNegocio(409, 'ESTADO', f"la rectificación de la nota {r['comprobante']} ya está {r['estado']}")
        desde = r['solicitada'] if d.estado == 'rectificada' and r['solicitada'] else r['fecha']
        if d.fecha.isoformat() < desde:
            raise ErrorNegocio(422, 'DATOS', f'la fecha no puede ser anterior al {desde}')
        if d.estado == 'solicitada':
            repo.solicitar_rectificacion(conn, nota_id, d.fecha.isoformat(), d.expediente)
        else:
            repo.cerrar_rectificacion(conn, nota_id, d.fecha.isoformat(), d.expediente)
        return _con_plazo(repo.rectificacion(conn, nota_id), d.fecha)
