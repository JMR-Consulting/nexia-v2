"""NEXIA Confección (D-113): maestros del taller. Operaciones con minutos estándar y tarifa de destajo, modelos con su ruta y
tallas, líneas de costura y operarios a destajo o jornal (C-2). El permiso confeccion.maestro.administrar lo exige la base."""
from decimal import Decimal
from typing import Literal

from fastapi import APIRouter, Depends, Path
from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.comun.errores import ErrorNegocio
from app.comun.sesion import token_actual
from app.confeccion import repositorio as repo
from app.db import transaccion

router = APIRouter(prefix='/api/confeccion', tags=['confeccion'])
UUID_RE = r'^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$'
MAQUINA = Literal['recta', 'remalladora', 'recubridora', 'atracadora', 'ojaladora', 'botonera', 'collaretera', 'manual', 'plancha', 'otra']
MINUTOS = Field(gt=0, max_digits=8, decimal_places=3)
TARIFA = Field(ge=0, max_digits=10, decimal_places=4)


class Estricto(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)


class OperacionDatos(Estricto):
    nombre: str = Field(min_length=1, max_length=120)
    maquina: MAQUINA
    minutos: Decimal = MINUTOS
    tarifa: Decimal = TARIFA


class OperacionNueva(OperacionDatos):
    codigo: str = Field(pattern=r'^[A-Z0-9_-]{1,20}$')


class OperacionCambio(OperacionDatos):
    activa: bool = True


class Paso(Estricto):
    operacion_id: str = Field(pattern=UUID_RE)
    minutos: Decimal | None = Field(default=None, gt=0, max_digits=8, decimal_places=3)      # si falta, el del catálogo
    tarifa: Decimal | None = Field(default=None, ge=0, max_digits=10, decimal_places=4)


class ModeloDatos(Estricto):
    nombre: str = Field(min_length=1, max_length=150)
    cliente_id: str | None = Field(default=None, pattern=UUID_RE)
    tallas: list[str] = Field(min_length=1, max_length=20)
    ruta: list[Paso] = Field(min_length=1, max_length=200)

    @model_validator(mode='after')
    def coherente(self):
        self.tallas = [t.strip().upper() for t in self.tallas]
        if any(not t or len(t) > 8 for t in self.tallas) or len(set(self.tallas)) < len(self.tallas):
            raise ValueError('las tallas van sin repetir y de hasta 8 caracteres')
        if len({p.operacion_id for p in self.ruta}) < len(self.ruta):
            raise ValueError('una operación va una sola vez en la ruta del modelo')
        return self


class ModeloNuevo(ModeloDatos):
    codigo: str = Field(pattern=r'^[A-Z0-9_-]{1,30}$')


class ModeloCambio(ModeloDatos):
    activo: bool = True


class LineaNueva(Estricto):
    codigo: str = Field(pattern=r'^[A-Z0-9_-]{1,20}$')
    nombre: str = Field(min_length=1, max_length=80)


class OperarioDatos(Estricto):
    nombre: str = Field(min_length=1, max_length=150)
    dni: str | None = Field(default=None, pattern=r'^[0-9]{8}$')
    pago: Literal['destajo', 'jornal']
    jornal: Decimal | None = Field(default=None, gt=0, max_digits=10, decimal_places=2)
    linea: str | None = Field(default=None, pattern=r'^[A-Z0-9_-]{1,20}$')

    @model_validator(mode='after')
    def coherente(self):
        if (self.pago == 'jornal') != (self.jornal is not None):
            raise ValueError('el jornal va solo, y siempre, con pago por jornal')
        return self


class OperarioNuevo(OperarioDatos):
    codigo: str = Field(pattern=r'^[A-Z0-9_-]{1,20}$')


class OperarioCambio(OperarioDatos):
    activo: bool = True


def _no_existe(x, que: str):
    if x is None:
        raise ErrorNegocio(404, 'NO_EXISTE', f'{que} inexistente')
    return x


@router.get('/operaciones')
def listar_operaciones(token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        return repo.operaciones(conn)


@router.post('/operaciones', status_code=201)
def crear_operacion(d: OperacionNueva, token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        return repo.crear_operacion(conn, d.model_dump())


@router.put('/operaciones/{operacion_id}')
def cambiar_operacion(d: OperacionCambio, operacion_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        return _no_existe(repo.cambiar_operacion(conn, operacion_id, d.model_dump()), 'operación')


def _ruta(conn, d: ModeloDatos) -> list[dict]:
    """Ruta con los minutos y la tarifa del catálogo cuando el modelo no los fija."""
    if d.cliente_id and not repo.cliente_existe(conn, d.cliente_id):
        raise ErrorNegocio(404, 'NO_EXISTE', 'cliente inexistente')
    ops = repo.operaciones_por_id(conn, [p.operacion_id for p in d.ruta])
    falta = next((p.operacion_id for p in d.ruta if p.operacion_id not in ops), None)
    if falta:
        raise ErrorNegocio(404, 'NO_EXISTE', f'operación inexistente: {falta}')
    inactiva = next((ops[p.operacion_id]['codigo'] for p in d.ruta if not ops[p.operacion_id]['activa']), None)
    if inactiva:
        raise ErrorNegocio(422, 'DATOS', f'la operación {inactiva} está inactiva')
    return [{'operacion_id': p.operacion_id, 'minutos': p.minutos or ops[p.operacion_id]['minutos'],
             'tarifa': p.tarifa if p.tarifa is not None else ops[p.operacion_id]['tarifa']} for p in d.ruta]


@router.get('/modelos')
def listar_modelos(token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        return repo.modelos(conn)


@router.post('/modelos', status_code=201)
def crear_modelo(d: ModeloNuevo, token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        ruta = _ruta(conn, d)
        i = repo.crear_modelo(conn, d.model_dump(exclude={'ruta'}))
        repo.fijar_ruta(conn, i, ruta)
        return repo.modelo(conn, i)


@router.get('/modelos/{modelo_id}')
def detalle_modelo(modelo_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        return _no_existe(repo.modelo(conn, modelo_id), 'modelo')


@router.put('/modelos/{modelo_id}')
def cambiar_modelo(d: ModeloCambio, modelo_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        ruta = _ruta(conn, d)
        _no_existe(repo.cambiar_modelo(conn, modelo_id, d.model_dump(exclude={'ruta'})) or None, 'modelo')
        repo.fijar_ruta(conn, modelo_id, ruta)
        return repo.modelo(conn, modelo_id)


@router.get('/lineas')
def listar_lineas(token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        return repo.lineas(conn)


@router.post('/lineas', status_code=201)
def crear_linea(d: LineaNueva, token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        return repo.crear_linea(conn, d.model_dump())


def _operario(conn, d: OperarioDatos) -> dict:
    x = d.model_dump(exclude={'linea'})
    x['linea_id'] = None
    if d.linea:
        x['linea_id'] = _no_existe(repo.linea_id(conn, d.linea), f'línea {d.linea}')
    return x


@router.get('/operarios')
def listar_operarios(token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        return repo.operarios(conn)


@router.post('/operarios', status_code=201)
def crear_operario(d: OperarioNuevo, token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        return repo.crear_operario(conn, _operario(conn, d))


@router.put('/operarios/{operario_id}')
def cambiar_operario(d: OperarioCambio, operario_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        return _no_existe(repo.cambiar_operario(conn, operario_id, _operario(conn, d)), 'operario')
