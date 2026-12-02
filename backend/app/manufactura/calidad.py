"""NEXIA Manufactura M.6: calidad en todas las etapas (D-166).

Cada empresa tiene su tabla de defectos. El inspector revisa una cantidad de prendas en una etapa de la OP y anota los defectos con su destino:
reproceso (vuelve a la etapa y sigue en proceso), segunda o merma. Las segundas y las mermas de la inspección salen del proceso de esa etapa como
un parte de avance ligado a la inspección, así el avance y la liquidación de la OP las cuentan una sola vez. Las segundas las registra Calidad
(D-022). El resumen da, por etapa y por defecto, lo revisado, lo defectuoso y su porcentaje."""
from datetime import date
from typing import Literal

from fastapi import APIRouter, Depends, Path, Query
from pydantic import Field, model_validator

from app.comun.errores import ErrorNegocio
from app.comun.sesion import token_actual
from app.db import transaccion
from app.manufactura import repositorio_calidad as repo
from app.manufactura.router import ETAPA, UUID_RE, Estricto, _abrir, _op

router = APIRouter(prefix='/api/manufactura', tags=['manufactura'])
CODIGO = r'^[A-Za-z0-9-]{1,10}$'


class Defecto(Estricto):
    codigo: str = Field(pattern=CODIGO)
    nombre: str = Field(min_length=2, max_length=80)
    activo: bool = True

    @model_validator(mode='after')
    def mayusculas(self):
        self.codigo = self.codigo.upper()
        return self


class Defectos(Estricto):
    defectos: list[Defecto] = Field(min_length=1, max_length=200)

    @model_validator(mode='after')
    def sin_repetir(self):
        if len({d.codigo for d in self.defectos}) < len(self.defectos):
            raise ValueError('cada defecto va una sola vez')
        return self


class Hallazgo(Estricto):
    defecto: str = Field(pattern=CODIGO)
    cantidad: int = Field(gt=0, le=1_000_000)
    destino: Literal['reproceso', 'segunda', 'merma']

    @model_validator(mode='after')
    def mayusculas(self):
        self.defecto = self.defecto.upper()
        return self


class Inspeccion(Estricto):
    fecha: date
    etapa: str = Field(pattern=ETAPA)
    inspector: str = Field(pattern=r'^[A-Za-z0-9-]{1,15}$')                    # código del inspector; su nombre vive en Planillas
    revisadas: int = Field(gt=0, le=1_000_000)
    resultado: Literal['aprobado', 'observado', 'rechazado']
    observacion: str | None = Field(default=None, min_length=2, max_length=200)
    defectos: list[Hallazgo] = Field(default=[], max_length=50)

    @model_validator(mode='after')
    def coherente(self):
        self.etapa, self.inspector = self.etapa.upper(), self.inspector.upper()
        if sum(h.cantidad for h in self.defectos) > self.revisadas:
            raise ValueError('las prendas con defecto no pueden pasar de las revisadas')
        if len({(h.defecto, h.destino) for h in self.defectos}) < len(self.defectos):
            raise ValueError('cada defecto va una vez por destino')
        if self.resultado != 'aprobado' and not self.defectos:
            raise ValueError('una inspección observada o rechazada anota sus defectos')
        return self


@router.get('/defectos')
def ver_defectos(token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        _abrir(conn, date.today().isoformat(), permiso=False, submodulo='calidad')
        return repo.defectos(conn)


@router.put('/defectos')
def guardar_defectos(d: Defectos, token: str = Depends(token_actual)):
    """Alta o cambio de los defectos de la empresa; uno que ya no se usa se desactiva, no se borra."""
    with transaccion(token) as conn:
        _abrir(conn, date.today().isoformat(), submodulo='calidad')
        repo.guardar_defectos(conn, [x.model_dump() for x in d.defectos])
        return repo.defectos(conn)


@router.post('/ops/{op_id}/inspecciones', status_code=201)
def inspeccionar(d: Inspeccion, op_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    """Inspección de calidad en una etapa de la OP. Las segundas y las mermas salen del proceso de esa etapa; el reproceso sigue en ella."""
    with transaccion(token) as conn:
        fecha = d.fecha.isoformat()
        _abrir(conn, fecha, submodulo='calidad')
        x = _op(conn, op_id)
        if x['estado'] not in ('abierta', 'en_proceso'):
            raise ErrorNegocio(409, 'ESTADO', f"la OP {x['registro']} está {x['estado'].replace('_', ' ')}")
        if d.fecha < date.fromisoformat(x['fecha']):
            raise ErrorNegocio(422, 'DATOS', 'la inspección no puede ser anterior a la OP')
        r = next((r for r in x['ruta'] if r['etapa'] == d.etapa), None)
        if r is None:
            raise ErrorNegocio(422, 'DATOS', f"la etapa {d.etapa} no está en la ruta de la OP {x['registro']}")
        activos = {f['codigo'] for f in repo.defectos(conn) if f['activo']}
        if faltan := sorted({h.defecto for h in d.defectos} - activos):
            raise ErrorNegocio(422, 'DATOS', f"defecto inexistente o inactivo: {', '.join(faltan)}")
        segunda = sum(h.cantidad for h in d.defectos if h.destino == 'segunda')
        merma = sum(h.cantidad for h in d.defectos if h.destino == 'merma')
        if segunda + merma > r['en_proceso']:
            raise ErrorNegocio(422, 'DATOS', f"en {r['nombre']} hay {r['en_proceso'].normalize():f} en proceso y la inspección saca {segunda + merma} como segunda o merma")
        i = repo.inspeccionar(conn, op_id, {k: getattr(d, k) for k in ('etapa', 'inspector', 'revisadas', 'resultado', 'observacion')} | {'fecha': fecha},
                              [h.model_dump() for h in d.defectos])
        if segunda + merma:
            repo.avance_de_calidad(conn, op_id, i, {'etapa': d.etapa, 'fecha': fecha, 'merma': merma, 'segunda': segunda,
                                                    'observacion': f'Calidad: inspección de {d.inspector}'})
        return repo.calidad(conn, fecha, fecha, d.etapa, op_id)


@router.get('/calidad')
def ver_calidad(desde: date = Query(), hasta: date = Query(), etapa: str | None = Query(default=None, pattern=ETAPA),
                op_id: str | None = Query(default=None, pattern=UUID_RE), token: str = Depends(token_actual)):
    if hasta < desde or (hasta - desde).days > 366:
        raise ErrorNegocio(422, 'DATOS', 'el rango va de «desde» a «hasta» y no pasa de un año')
    with transaccion(token) as conn:
        _abrir(conn, date.today().isoformat(), permiso=False, submodulo='calidad')
        return repo.calidad(conn, desde.isoformat(), hasta.isoformat(), etapa.upper() if etapa else None, op_id)
