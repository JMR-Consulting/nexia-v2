"""NEXIA Confección (D-113): maestros del taller. Operaciones con minutos estándar y tarifa de destajo, modelos con su ruta y
tallas, líneas de costura y operarios a destajo o jornal (C-2). El permiso confeccion.maestro.administrar lo exige la base."""
from datetime import date
from decimal import Decimal
from typing import Literal

from fastapi import APIRouter, Depends, Path
from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.comun.errores import ErrorNegocio
from app.comun.sesion import token_actual
from app.confeccion import calculo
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


# ---- Bloque 4.2: parámetros, cotizador y orden de servicio (D-114) ----
class Parametros(Estricto):
    costo_minuto: Decimal = Field(gt=0, max_digits=10, decimal_places=4)
    eficiencia: Decimal = Field(gt=0, le=100, max_digits=5, decimal_places=2)
    margen: Decimal = Field(ge=0, lt=100, max_digits=5, decimal_places=2)


class Cotizacion(Estricto):
    modelo_id: str = Field(pattern=UUID_RE)
    cantidad: int = Field(gt=0, le=1_000_000)
    precio: Decimal | None = Field(default=None, gt=0, max_digits=12, decimal_places=4)


class LineaOrden(Estricto):
    color: str = Field(min_length=1, max_length=40)
    talla: str = Field(min_length=1, max_length=8)
    cantidad: int = Field(gt=0, le=1_000_000)


class OrdenNueva(Estricto):
    cliente_id: str = Field(pattern=UUID_RE)
    modelo_id: str = Field(pattern=UUID_RE)
    referencia: str | None = Field(default=None, min_length=1, max_length=60)
    precio: Decimal = Field(gt=0, max_digits=12, decimal_places=4)
    fecha_recepcion: date
    fecha_entrega: date
    lineas: list[LineaOrden] = Field(min_length=1, max_length=400)

    @model_validator(mode='after')
    def coherente(self):
        if self.fecha_entrega < self.fecha_recepcion:
            raise ValueError('la entrega no puede ser anterior a la recepción')
        for x in self.lineas:
            x.color, x.talla = x.color.strip().upper(), x.talla.strip().upper()
        if len({(x.color, x.talla) for x in self.lineas}) < len(self.lineas):
            raise ValueError('cada color y talla va una sola vez')
        return self


def _parametros(conn) -> dict:
    p = repo.parametros(conn)
    if p is None:
        raise ErrorNegocio(409, 'SIN_PARAMETROS', 'registre primero el costo minuto, la eficiencia y el margen del taller en «Parámetros del taller»')
    return p


def _modelo_listo(conn, modelo_id: str) -> dict:
    m = _no_existe(repo.modelo(conn, modelo_id), 'modelo')
    if not m['activo']:
        raise ErrorNegocio(422, 'DATOS', f"el modelo {m['codigo']} está inactivo")
    return m


@router.get('/parametros')
def ver_parametros(token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        return repo.parametros(conn) or {'costo_minuto': None, 'eficiencia': None, 'margen': None, 'actualizado_en': None}


@router.put('/parametros')
def fijar_parametros(d: Parametros, token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        repo.fijar_parametros(conn, d.model_dump())
        return repo.parametros(conn)


@router.post('/cotizar')
def cotizar(d: Cotizacion, token: str = Depends(token_actual)):
    """Costo por prenda, precio mínimo para el margen objetivo y, si se da el precio, margen, totales y detracción."""
    with transaccion(token) as conn:
        p = _parametros(conn)
        m = _modelo_listo(conn, d.modelo_id)
        return {'modelo': m['codigo'], **calculo.cotizar(m['minutos'], m['tarifa'], p['costo_minuto'], p['eficiencia'], p['margen'], d.cantidad, d.precio,
                                                         repo.tasa_igv(conn, date.today().isoformat()))}


@router.post('/ordenes', status_code=201)
def crear_orden(d: OrdenNueva, token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        repo.exigir_permiso_orden(conn)
        p = _parametros(conn)
        if not repo.cliente_existe(conn, d.cliente_id):
            raise ErrorNegocio(404, 'NO_EXISTE', 'cliente inexistente')
        m = _modelo_listo(conn, d.modelo_id)
        fuera = sorted({x.talla for x in d.lineas} - set(m['tallas']))
        if fuera:
            raise ErrorNegocio(422, 'DATOS', f"la talla {fuera[0]} no es del modelo {m['codigo']} ({', '.join(m['tallas'])})")
        cab = {'cliente_id': d.cliente_id, 'modelo_id': d.modelo_id, 'referencia': d.referencia, 'precio': d.precio,
               'fecha_recepcion': d.fecha_recepcion.isoformat(), 'fecha_entrega': d.fecha_entrega.isoformat(), 'minutos_prenda': m['minutos'],
               'destajo_prenda': m['tarifa'], 'costo_minuto': p['costo_minuto'], 'eficiencia': p['eficiencia'],
               'costo_prenda': calculo.costo_prenda(m['minutos'], p['costo_minuto'], p['eficiencia']), 'nombre_objeto': f"{m['codigo']} · {m['nombre']}"[:200]}
        return _detalle(conn, repo.crear_orden(conn, cab, [x.model_dump() for x in d.lineas]))


def _detalle(conn, i: str) -> dict:
    o = _no_existe(repo.orden(conn, i), 'orden de servicio')
    p = repo.parametros(conn)
    cot = calculo.cotizar(o['minutos_prenda'], o['destajo_prenda'], o['costo_minuto'], o['eficiencia'], p['margen'] if p else Decimal('0'), o['prendas'],
                          o['precio'], repo.tasa_igv(conn, o['fecha_recepcion']))
    return {**o, 'cotizacion': cot}


@router.get('/ordenes')
def listar_ordenes(estado: Literal['registrada', 'en_proceso', 'despachada', 'cerrada', 'anulada'] | None = None, token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        return repo.ordenes(conn, estado)


@router.get('/ordenes/{orden_id}')
def detalle_orden(orden_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        return _detalle(conn, orden_id)
