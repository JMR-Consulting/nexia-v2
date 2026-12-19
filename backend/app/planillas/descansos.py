"""Planillas (D-188): descansos médicos con su CITT. La planilla del mes toma de aquí los días pagados por el empleador y los subsidiados
por EsSalud (incapacidad desde el día 21 del año y maternidad); la PLAME, sus días de suspensión (Tabla 21: 20, 21 y 22)."""
from datetime import date
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Path, Query, Response
from pydantic import Field, StringConstraints, model_validator

from app.comun.errores import ErrorNegocio
from app.comun.sesion import lectura, token_actual
from app.db import transaccion
from app.planillas import repositorio as repo
from app.planillas.router import UUID_RE, Estricto, _modulo

router = APIRouter(prefix='/api/planillas/descansos', dependencies=[Depends(lectura('planillas.planilla.consultar'))], tags=['planillas'])
MATERNIDAD_MAXIMO = 128                       # 98 días, más 30 por parto múltiple o nacimiento con discapacidad (Ley 29992)


class Descanso(Estricto):
    contrato_id: str = Field(pattern=UUID_RE)
    tipo: Literal['enfermedad', 'maternidad']
    citt: Annotated[str, StringConstraints(pattern=r'^[A-Z0-9-]{3,30}$')]
    desde: date
    hasta: date

    @model_validator(mode='after')
    def _rango(self):
        if self.hasta < self.desde:
            raise ValueError('el descanso termina antes de empezar')
        dias = (self.hasta - self.desde).days + 1
        if dias > (MATERNIDAD_MAXIMO if self.tipo == 'maternidad' else 365):
            raise ValueError(f'un descanso por {self.tipo} no pasa de {MATERNIDAD_MAXIMO if self.tipo == "maternidad" else 365} días')
        return self


@router.get('')
def ver_descansos(desde: date | None = Query(None), hasta: date | None = Query(None), contrato_id: str | None = Query(None, pattern=UUID_RE),
                  token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        _modulo(conn)
        return repo.descansos(conn, desde and desde.isoformat(), hasta and hasta.isoformat(), contrato_id)


@router.post('', status_code=201)
def registrar_descanso(d: Descanso, token: str = Depends(token_actual)):
    """Registra un descanso médico mientras la planilla de su primer mes esté abierta; no se superpone con otro del mismo contrato."""
    with transaccion(token) as conn:
        repo.exigir_permiso(conn, 'planillas.planilla.cerrar')
        _modulo(conn)
        k = repo.contrato(conn, d.contrato_id)
        if k is None:
            raise ErrorNegocio(404, 'NO_EXISTE', 'contrato inexistente')
        if d.desde < k['ingreso'] or (k['cese'] and d.hasta > k['cese']):
            raise ErrorNegocio(422, 'DATOS', f"el descanso está fuera del contrato (del {k['ingreso']}{' al ' + str(k['cese']) if k['cese'] else ''})")
        ultima = repo.ultima_cerrada(conn)
        if ultima and d.desde.isoformat()[:7] <= ultima:
            raise ErrorNegocio(409, 'CERRADA', f'la planilla de {ultima} ya está cerrada: el descanso empieza en un mes posterior')
        if repo.citt_registrado(conn, d.citt):
            raise ErrorNegocio(409, 'DUPLICADO', f'el CITT {d.citt} ya está registrado')
        otro = repo.descanso_superpuesto(conn, d.contrato_id, d.desde.isoformat(), d.hasta.isoformat())
        if otro:
            raise ErrorNegocio(409, 'SUPERPUESTO', f'el descanso se superpone con el del CITT {otro}')
        return repo.descanso(conn, repo.registrar_descanso(conn, {**d.model_dump(), 'desde': d.desde.isoformat(), 'hasta': d.hasta.isoformat()}))


@router.delete('/{descanso_id}', status_code=204)
def anular_descanso(descanso_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    """Anula un descanso cuyo primer mes no tenga la planilla cerrada."""
    with transaccion(token) as conn:
        repo.exigir_permiso(conn, 'planillas.planilla.cerrar')
        _modulo(conn)
        x = repo.descanso(conn, descanso_id)
        if x is None:
            raise ErrorNegocio(404, 'NO_EXISTE', 'descanso inexistente')
        ultima = repo.ultima_cerrada(conn)
        if ultima and x['desde'].isoformat()[:7] <= ultima:
            raise ErrorNegocio(409, 'CERRADA', f'la planilla de {ultima} ya está cerrada: el descanso ya entró en una planilla')
        repo.anular_descanso(conn, descanso_id)
    return Response(status_code=204)
