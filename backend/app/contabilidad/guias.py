"""Control de guías de remisión sin factura (D-223, P-84).

La empresa registra las guías de remisión del remitente que emitió, a mano o pegadas desde la lista de SUNAT o de su sistema de emisión,
con el motivo de traslado del catálogo 20. Las guías de venta (01, 03, 09, 14 y 18) deben ampararse en una factura o boleta: el control las
cruza con las guías del remitente adjuntas al expediente de los comprobantes de venta (D-146) y alerta las que no tienen comprobante,
con los días transcurridos desde su emisión. Un traslado de venta sin comprobante es una venta no declarada para SUNAT.
"""
from datetime import date
from typing import Literal

from fastapi import APIRouter, Depends, Path, Query, Response
from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.comun.errores import ErrorNegocio
from app.comun.sesion import token_actual
from app.contabilidad import repositorio_guias as repo
from app.contabilidad.expedientes import _abrir
from app.contabilidad.repositorio_requerimientos import exigir_permiso
from app.db import transaccion

router = APIRouter(prefix='/api/contabilidad', tags=['contabilidad'])
UUID_RE = r'^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$'
MOTIVOS = {'01': 'Venta', '02': 'Compra', '03': 'Venta con entrega a terceros', '04': 'Traslado entre establecimientos de la misma empresa',
           '05': 'Consignación', '06': 'Devolución', '07': 'Recojo de bienes transformados', '08': 'Importación', '09': 'Exportación', '13': 'Otros',
           '14': 'Venta sujeta a confirmación del comprador', '17': 'Traslado de bienes para transformación', '18': 'Traslado por emisor itinerante',
           '19': 'Traslado a zona primaria'}
Motivo = Literal['01', '02', '03', '04', '05', '06', '07', '08', '09', '13', '14', '17', '18', '19']


class Estricto(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)


class Guia(Estricto):
    guia: str = Field(pattern=r'^[A-Z0-9]{1,4}-[0-9]{1,8}$')
    fecha: date
    motivo: Motivo
    destinatario: str | None = Field(default=None, pattern=r'^[0-9A-Z]{8,15}$')
    nombre: str | None = Field(default=None, min_length=2, max_length=120)


class Carga(Estricto):
    guias: list[Guia] = Field(min_length=1, max_length=2000)

    @model_validator(mode='after')
    def _unicas(self):
        vistas, repetidas = set(), set()
        for g in self.guias:
            (repetidas if g.guia in vistas else vistas).add(g.guia)
        if repetidas:
            raise ValueError(f"guías repetidas en la carga: {', '.join(sorted(repetidas))}")
        return self


@router.post('/guias', status_code=201)
def registrar(d: Carga, token: str = Depends(token_actual)):
    """Todo o nada: si una guía ya estaba registrada, no se registra ninguna."""
    with transaccion(token) as conn:
        _abrir(conn)
        exigir_permiso(conn)
        ya = repo.repetidas(conn, [g.guia for g in d.guias])
        if ya:
            raise ErrorNegocio(409, 'EXISTE', f"guías ya registradas: {', '.join(ya)}")
        repo.registrar(conn, [g.model_dump(mode='json') for g in d.guias])
        return {'registradas': len(d.guias)}


@router.delete('/guias/{guia_id}', status_code=204)
def borrar(guia_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        _abrir(conn)
        exigir_permiso(conn)
        if repo.borrar(conn, guia_id) is None:
            raise ErrorNegocio(404, 'NO_EXISTE', 'guía inexistente')
        return Response(status_code=204)


@router.get('/controles/guias-sin-factura')
def guias_sin_factura(periodo: str = Query(pattern=r'^[0-9]{4}-(0[1-9]|1[0-2])$'), al: date | None = None,
                      estado: Literal['sin_factura', 'facturada', 'no_requiere'] | None = None, token: str = Depends(token_actual)):
    """Guías emitidas en el periodo: sin_factura (de venta, sin comprobante), facturada o no_requiere (el motivo no es una venta).
    Los días se cuentan desde la emisión hasta `al` (hoy por defecto)."""
    with transaccion(token) as conn:
        _abrir(conn)
        filas = []
        for g in repo.guias(conn, periodo, (al or date.today()).isoformat()):
            requiere = g.pop('requiere')
            e = 'no_requiere' if not requiere else 'facturada' if g['comprobantes'] else 'sin_factura'
            filas.append({**g, 'motivo_nombre': MOTIVOS[g['motivo']], 'estado': e})
        resumen = {k: sum(1 for g in filas if g['estado'] == k) for k in ('sin_factura', 'facturada', 'no_requiere')}
        return {'periodo': periodo, 'resumen': resumen, 'guias': [g for g in filas if estado is None or g['estado'] == estado]}
