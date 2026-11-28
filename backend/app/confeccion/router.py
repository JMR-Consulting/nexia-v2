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
ESTADO = Literal['registrada', 'recibida', 'en_proceso', 'en_auditoria', 'observada', 'aprobada', 'despachada', 'facturada', 'cerrada', 'anulada']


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
def listar_ordenes(estado: ESTADO | None = None, token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        return repo.ordenes(conn, estado)


@router.get('/ordenes/{orden_id}')
def detalle_orden(orden_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        return _detalle(conn, orden_id)


# ---- Bloque 4.3: avíos del modelo y recepción de cortes y avíos con la guía del cliente (D-115) ----
CANTIDAD = Field(ge=0, max_digits=14, decimal_places=4)


class AvioModelo(Estricto):
    item_id: str = Field(pattern=UUID_RE)
    consumo: Decimal = Field(gt=0, max_digits=12, decimal_places=4)
    merma: Decimal = Field(default=Decimal('0'), ge=0, lt=100, max_digits=5, decimal_places=2)


class AviosModelo(Estricto):
    avios: list[AvioModelo] = Field(max_length=60)

    @model_validator(mode='after')
    def sin_repetir(self):
        if len({a.item_id for a in self.avios}) < len(self.avios):
            raise ValueError('cada avío va una sola vez en el modelo')
        return self


class PaqueteRecibido(Estricto):
    color: str = Field(min_length=1, max_length=40)
    talla: str = Field(min_length=1, max_length=8)
    cantidad_guia: int = Field(gt=0, le=100_000)
    recibidas: int = Field(ge=0, le=100_000)
    falladas: int = Field(default=0, ge=0, le=100_000)


class AvioRecibido(Estricto):
    item_id: str = Field(pattern=UUID_RE)
    cantidad_guia: Decimal = CANTIDAD
    recibida: Decimal = CANTIDAD


class RecepcionNueva(Estricto):
    guia: str = Field(pattern=r'^[A-Za-z0-9]{4}-[0-9]{1,8}$')
    fecha: date
    observacion: str | None = Field(default=None, min_length=1, max_length=300)
    paquetes: list[PaqueteRecibido] = Field(max_length=2000)
    avios: list[AvioRecibido] = Field(default=[], max_length=60)

    @model_validator(mode='after')
    def coherente(self):
        self.guia = self.guia.upper()
        if not self.paquetes and not self.avios:
            raise ValueError('la recepción lleva paquetes de cortes, avíos o ambos')
        for p in self.paquetes:
            p.color, p.talla = p.color.strip().upper(), p.talla.strip().upper()
            if p.falladas > p.recibidas:
                raise ValueError(f'paquete {p.color} {p.talla}: las falladas no pueden pasar de las recibidas')
        if len({a.item_id for a in self.avios}) < len(self.avios):
            raise ValueError('cada avío va una sola vez en la recepción')
        return self


def _items_avio(conn, ids: list[str]) -> None:
    items = repo.items_avio(conn, ids)
    for i in ids:
        if i not in items:
            raise ErrorNegocio(404, 'NO_EXISTE', 'ítem inexistente')
        if items[i]['tipo'] not in ('hilo', 'avio'):
            raise ErrorNegocio(422, 'DATOS', f"el ítem {items[i]['codigo']} no es hilo ni avío")


@router.get('/modelos/{modelo_id}/avios')
def ver_avios_modelo(modelo_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        if not repo.modelo_existe(conn, modelo_id):
            raise ErrorNegocio(404, 'NO_EXISTE', 'modelo inexistente')
        return repo.avios_modelo(conn, modelo_id)


@router.put('/modelos/{modelo_id}/avios')
def fijar_avios_modelo(d: AviosModelo, modelo_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    """Reemplaza los avíos por prenda del modelo (hilo, botones, twill tapes, etiquetas…) con su consumo y merma permitida."""
    with transaccion(token) as conn:
        if not repo.modelo_existe(conn, modelo_id):
            raise ErrorNegocio(404, 'NO_EXISTE', 'modelo inexistente')
        _items_avio(conn, [a.item_id for a in d.avios])
        repo.fijar_avios(conn, modelo_id, [a.model_dump() for a in d.avios])
        return repo.avios_modelo(conn, modelo_id)


def _recepciones(conn, orden_id: str) -> dict:
    return {'recepciones': repo.recepciones(conn, orden_id), 'control': {'prendas': repo.control_prendas(conn, orden_id), 'avios': repo.control_avios(conn, orden_id)}}


@router.post('/ordenes/{orden_id}/recepciones', status_code=201)
def registrar_recepcion(d: RecepcionNueva, orden_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    """Cortes en paquetes y avíos que trae la guía del cliente: lo que dice la guía, lo recibido y lo fallado. Pasa la orden a «recibida»."""
    with transaccion(token) as conn:
        repo.exigir_permiso_orden(conn)
        estado = repo.estado_orden(conn, orden_id)
        if estado is None:
            raise ErrorNegocio(404, 'NO_EXISTE', 'orden de servicio inexistente')
        if estado not in ('registrada', 'recibida', 'en_proceso'):
            raise ErrorNegocio(409, 'ESTADO', f'la orden está {estado.replace("_", " ")}: ya no recibe cortes ni avíos')
        o = repo.orden(conn, orden_id)
        lineas = {(x['color'], x['talla']) for x in o['lineas']}
        for p in d.paquetes:
            if (p.color, p.talla) not in lineas:
                raise ErrorNegocio(422, 'DATOS', f'el color {p.color} talla {p.talla} no está en la orden {o["registro"]}')
        _items_avio(conn, [a.item_id for a in d.avios])
        cab = {'guia': d.guia, 'fecha': d.fecha.isoformat(), 'observacion': d.observacion}
        repo.crear_recepcion(conn, orden_id, cab, [p.model_dump() for p in d.paquetes], [a.model_dump() for a in d.avios])
        return _recepciones(conn, orden_id)


@router.get('/ordenes/{orden_id}/recepciones')
def ver_recepciones(orden_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    """Recepciones de la orden y control: pedido contra recibido útil por color y talla; avíos esperados contra recibidos."""
    with transaccion(token) as conn:
        if repo.estado_orden(conn, orden_id) is None:
            raise ErrorNegocio(404, 'NO_EXISTE', 'orden de servicio inexistente')
        return _recepciones(conn, orden_id)
