"""NEXIA Confección (D-113): maestros del taller. Operaciones con minutos estándar y tarifa de destajo, modelos con su ruta y
tallas, líneas de costura y operarios a destajo o jornal (C-2). El permiso confeccion.maestro.administrar lo exige la base."""
import hashlib
from datetime import date, timedelta
from decimal import Decimal
from typing import Literal
from urllib.parse import quote

from fastapi import APIRouter, Depends, File, Path, Query, UploadFile
from fastapi.responses import Response
from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.comun.errores import ErrorNegocio
from app.comun.sesion import token_actual
from app.confeccion import calculo, tickets
from app.confeccion import repositorio as repo
from app.db import transaccion
from app.plataforma import eventos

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


SISTEMA = Literal['linea', 'prenda_completa', 'modular']


class LineaNueva(Estricto):
    codigo: str = Field(pattern=r'^[A-Z0-9_-]{1,20}$')
    nombre: str = Field(min_length=1, max_length=80)
    sistema: SISTEMA = 'linea'


class OperarioDatos(Estricto):
    nombre: str = Field(min_length=1, max_length=150)
    dni: str | None = Field(default=None, pattern=r'^[0-9]{8}$')
    pago: Literal['destajo', 'jornal']
    jornal: Decimal | None = Field(default=None, gt=0, max_digits=10, decimal_places=2)
    linea: str | None = Field(default=None, pattern=r'^[A-Z0-9_-]{1,20}$')
    # D-130: planilla (5.ª), a domicilio, recibo por honorarios (4.ª, con su RUC) o recibo simple (sin comprobante válido)
    modalidad: Literal['planilla', 'domicilio', 'honorarios', 'recibo_simple'] = 'planilla'
    ruc: str | None = Field(default=None, pattern=r'^10[0-9]{9}$')

    @model_validator(mode='after')
    def coherente(self):
        if (self.pago == 'jornal') != (self.jornal is not None):
            raise ValueError('el jornal va solo, y siempre, con pago por jornal')
        if self.pago == 'jornal' and self.modalidad != 'planilla':
            raise ValueError('el operario por jornal va en la planilla general')
        if (self.modalidad == 'honorarios') != (self.ruc is not None):
            raise ValueError('el RUC va solo, y siempre, con recibo por honorarios')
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
    cargas: Decimal = Field(default=Decimal('0'), ge=0, le=100, max_digits=5, decimal_places=2)   # % de cargas sociales sobre el destajo (D-119)
    centro_costo: str | None = Field(default=None, pattern=r'^[A-Z0-9_.-]{1,20}$')   # del 639101 de honorarios y recibos simples (D-130)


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
    sistema: SISTEMA = 'linea'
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
        return repo.parametros(conn) or {'costo_minuto': None, 'eficiencia': None, 'margen': None, 'cargas': None, 'centro_costo': None, 'actualizado_en': None}


@router.put('/parametros')
def fijar_parametros(d: Parametros, token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        if d.centro_costo and not repo.centro_existe(conn, d.centro_costo):
            raise ErrorNegocio(404, 'NO_EXISTE', f'centro de costo {d.centro_costo} inexistente')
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
        return _detalle(conn, _nueva_orden(conn, d))


def _nueva_orden(conn, d: OrdenNueva) -> str:
    """Valida contra los parámetros y el modelo y registra la orden; la usan el registro directo y el requerimiento de Comercial (D-147)."""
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
           'costo_prenda': calculo.costo_prenda(m['minutos'], p['costo_minuto'], p['eficiencia']), 'sistema': d.sistema, 'nombre_objeto': f"{m['codigo']} · {m['nombre']}"[:200]}
    return repo.crear_orden(conn, cab, [x.model_dump() for x in d.lineas])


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


# ---- Bloque 4.4: tramos, ticket con cupones, registro por escaneo o tecleo, horas y destajo (D-116) ----
class Tramo(Estricto):
    nombre: str = Field(min_length=1, max_length=60)
    secuencias: list[int] = Field(min_length=1, max_length=200)


class Tramos(Estricto):
    sistema: SISTEMA
    tramos: list[Tramo] | None = Field(default=None, min_length=1, max_length=99)


class Cupon(Estricto):
    ficha: int = Field(ge=1, le=9999)
    codigo: str = Field(pattern=r'^[0-9]{10}$')
    fecha: date
    cantidad: int | None = Field(default=None, gt=0, le=100_000)     # solo si el paquete se divide entre dos
    origen: Literal['cupon', 'parte'] = 'cupon'


class HorasOperario(Estricto):
    ficha: int = Field(ge=1, le=8999)
    horas: Decimal = Field(gt=0, le=24, max_digits=4, decimal_places=2)


class Asistencia(Estricto):
    fecha: date
    horas: list[HorasOperario] = Field(max_length=500)

    @model_validator(mode='after')
    def sin_repetir(self):
        if len({h.ficha for h in self.horas}) < len(self.horas):
            raise ValueError('cada operario va una sola vez en el día')
        return self


def _orden_existe(conn, orden_id: str) -> str:
    estado = repo.estado_orden(conn, orden_id)
    if estado is None:
        raise ErrorNegocio(404, 'NO_EXISTE', 'orden de servicio inexistente')
    return estado


def _tramos(conn, orden_id: str) -> dict:
    o = repo.orden(conn, orden_id)
    return {'sistema': o['sistema'], 'operaciones': repo.orden_operaciones(conn, orden_id), 'tramos': repo.tramos(conn, orden_id),
            'bloqueado': repo.con_avance(conn, orden_id)}


@router.get('/ordenes/{orden_id}/tramos')
def ver_tramos(orden_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    """Ruta de la orden y su agrupación en tramos: cada tramo es un cupón del ticket."""
    with transaccion(token) as conn:
        _orden_existe(conn, orden_id)
        return _tramos(conn, orden_id)


@router.put('/ordenes/{orden_id}/tramos')
def fijar_tramos(d: Tramos, orden_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    """Sistema de costura de la orden y sus tramos. Sin tramos: uno por operación (línea) o uno solo (prenda completa, modular)."""
    with transaccion(token) as conn:
        repo.exigir_permiso_orden(conn)
        estado = _orden_existe(conn, orden_id)
        if estado in ('despachada', 'facturada', 'cerrada', 'anulada') or repo.con_avance(conn, orden_id):
            raise ErrorNegocio(409, 'ESTADO', 'la orden ya tiene cupones registrados o salió: sus tramos no cambian')
        repo.fijar_sistema(conn, orden_id, d.sistema)
        if d.tramos is None:
            tr = repo.tramos_por_defecto(conn, orden_id, d.sistema)
        else:
            ruta = sorted(x['secuencia'] for x in repo.orden_operaciones(conn, orden_id))
            usadas = sorted(s for t in d.tramos for s in t.secuencias)
            if usadas != ruta:
                raise ErrorNegocio(422, 'DATOS', 'cada operación de la ruta va en un solo tramo, sin faltar ninguna')
            tr = [t.model_dump() for t in d.tramos]
        repo.fijar_tramos(conn, orden_id, tr)
        return _tramos(conn, orden_id)


@router.get('/ordenes/{orden_id}/tickets')
def imprimir_tickets(orden_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    """PDF A4 con un ticket por paquete recibido y un cupón por tramo."""
    with transaccion(token) as conn:
        _orden_existe(conn, orden_id)
        o = repo.orden(conn, orden_id)
        paquetes = repo.paquetes_ticket(conn, orden_id)
        if not paquetes:
            raise ErrorNegocio(409, 'SIN_PAQUETES', 'la orden aún no tiene paquetes recibidos: registre primero la guía del cliente')
        contenido = tickets.pdf(o, repo.numero_orden(conn, orden_id), paquetes, repo.tramos(conn, orden_id))
        return Response(content=contenido, media_type='application/pdf',
                        headers={'Content-Disposition': f'inline; filename="tickets_{o["registro"]}.pdf"', 'Cache-Control': 'no-store'})


@router.post('/cupones', status_code=201)
def registrar_cupon(d: Cupon, token: str = Depends(token_actual)):
    """Un cupón escaneado o tecleado a nombre de la ficha que lo cobra. La cantidad sale del paquete; el importe, del tramo."""
    with transaccion(token) as conn:
        repo.exigir_permiso_produccion(conn)
        c = repo.cobrador(conn, d.ficha)
        if c is None:
            raise ErrorNegocio(404, 'NO_EXISTE', f'no hay operario ni módulo con la ficha {d.ficha}')
        if not c['activo']:
            raise ErrorNegocio(422, 'DATOS', f"el operario {c['nombre']} está inactivo")
        if c['tipo'] == 'modulo' and c['sistema'] != 'modular':
            raise ErrorNegocio(422, 'DATOS', f"la ficha {d.ficha} es de la línea {c['codigo']}, que no trabaja como módulo")
        leido = calculo.leer_cupon(d.codigo)
        if leido is None:
            raise ErrorNegocio(422, 'CODIGO', f'el código {d.codigo} está mal digitado: revise los números')
        x = repo.cupon(conn, *leido)
        if x is None:
            raise ErrorNegocio(404, 'NO_EXISTE', f'el cupón {tickets.legible(d.codigo)} no es de una orden abierta, o su paquete o tramo no existe')
        if x['estado'] not in ('recibida', 'en_proceso', 'en_auditoria', 'observada'):
            raise ErrorNegocio(409, 'ESTADO', f"la orden {x['orden']} está {x['estado'].replace('_', ' ')}: no recibe cupones")
        if (x['sistema'] == 'modular') != (c['tipo'] == 'modulo'):
            raise ErrorNegocio(422, 'DATOS', f"en la orden {x['orden']} los cupones los cobra " + ('el módulo' if x['sistema'] == 'modular' else 'cada operario'))
        ya = repo.registrado(conn, x['paquete_id'], x['tramo'])
        resta = x['utiles'] - ya['cantidad']
        if resta <= 0:
            raise ErrorNegocio(409, 'CUPON_REGISTRADO', f"el cupón {tickets.legible(d.codigo)} ya fue registrado ({ya['cobradores']}, {ya['fecha']})")
        cantidad = d.cantidad or resta
        if cantidad > resta:
            raise ErrorNegocio(422, 'DATOS', f'al cupón le quedan {resta} prendas por registrar')
        repo.registrar_avance(conn, {'orden_id': x['orden_id'], 'paquete_id': x['paquete_id'], 'tramo': x['tramo'], 'cantidad': cantidad,
                                     'operario_id': c['id'] if c['tipo'] == 'operario' else None, 'linea_id': c['id'] if c['tipo'] == 'modulo' else None,
                                     'fecha': d.fecha.isoformat(), 'origen': d.origen})
        tarifa = x['tarifa'] if c['tipo'] == 'modulo' or c['pago'] == 'destajo' else Decimal('0')
        return {'cupon': tickets.legible(d.codigo), 'orden': x['orden'], 'paquete': x['paquete'], 'color': x['color'], 'talla': x['talla'],
                'tramo': x['tramo'], 'tramo_nombre': x['tramo_nombre'], 'ficha': c['ficha'], 'cobrador': c['nombre'], 'tipo': c['tipo'],
                'cantidad': cantidad, 'minutos': (x['minutos'] * cantidad).quantize(Decimal('0.001')), 'importe': (tarifa * cantidad).quantize(Decimal('0.01'))}


@router.get('/asistencia')
def ver_asistencia(fecha: date, token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        return repo.asistencia(conn, fecha.isoformat())


@router.put('/asistencia')
def fijar_asistencia(d: Asistencia, token: str = Depends(token_actual)):
    """Horas trabajadas por operario en el día (reemplaza las del día): base del reparto del módulo y de la eficiencia."""
    with transaccion(token) as conn:
        repo.exigir_permiso_produccion(conn)
        ops = repo.operarios_por_ficha(conn, [h.ficha for h in d.horas])
        falta = next((h.ficha for h in d.horas if h.ficha not in ops), None)
        if falta:
            raise ErrorNegocio(404, 'NO_EXISTE', f'no hay operario con la ficha {falta}')
        repo.fijar_asistencia(conn, d.fecha.isoformat(), [{'operario_id': ops[h.ficha]['id'], 'horas': h.horas} for h in d.horas])
        return repo.asistencia(conn, d.fecha.isoformat())


@router.get('/destajo')
def liquidar_destajo(desde: date, hasta: date = Query(), token: str = Depends(token_actual)):
    """Liquidación del periodo: cupones propios de cada operario más su parte del módulo por horas (C-11); eficiencia con sus horas."""
    if hasta < desde or (hasta - desde).days > 62:
        raise ErrorNegocio(422, 'DATOS', 'el periodo va de una fecha a otra igual o posterior, de hasta dos meses')
    with transaccion(token) as conn:
        ops = repo.destajo_operarios(conn, desde.isoformat(), hasta.isoformat())
        mods = repo.destajo_modulos(conn, desde.isoformat(), hasta.isoformat())
        for o in ops:
            o['importe_modulo'], o['minutos_modulo'] = Decimal('0.00'), Decimal('0.000')
        for m in mods:
            horas = {o['id']: o['horas'] for o in ops if o['linea_id'] == m['id'] and o['horas'] > 0}
            parte, minutos = calculo.repartir(m['importe'], horas), calculo.repartir(m['minutos'], horas)
            m['horas'] = sum(horas.values(), Decimal('0.00'))
            m['por_repartir'] = Decimal('0.00') if parte else m['importe']
            for o in ops:
                if o['id'] in parte:
                    o['importe_modulo'], o['minutos_modulo'] = parte[o['id']], minutos[o['id']].quantize(Decimal('0.001'))
            del m['id']
        for o in ops:
            o['total'] = o['importe'] + o['importe_modulo']
            producidos = o['minutos'] + o['minutos_modulo']
            o['eficiencia'] = (producidos / (o['horas'] * 60) * 100).quantize(Decimal('0.1')) if o['horas'] > 0 else None
            del o['id'], o['linea_id']
        return {'desde': desde.isoformat(), 'hasta': hasta.isoformat(), 'operarios': ops, 'modulos': mods,
                'total': sum((o['total'] for o in ops), Decimal('0.00')) + sum((m['por_repartir'] for m in mods), Decimal('0.00'))}


# ---- Bloque 4.5: liquidación y devolución de avíos, calidad interna (D-117) ----
DEFECTO = Literal['costura_salida', 'puntada_saltada', 'fruncido', 'medida', 'mancha', 'rotura', 'pieza_cambiada', 'otro']


class AvioDevuelto(Estricto):
    item_id: str = Field(pattern=UUID_RE)
    cantidad: Decimal = Field(gt=0, max_digits=14, decimal_places=4)


class DevolucionNueva(Estricto):
    guia: str = Field(pattern=r'^[A-Za-z0-9]{4}-[0-9]{1,8}$')
    fecha: date
    observacion: str | None = Field(default=None, min_length=1, max_length=300)
    avios: list[AvioDevuelto] = Field(min_length=1, max_length=60)

    @model_validator(mode='after')
    def coherente(self):
        self.guia = self.guia.upper()
        if len({a.item_id for a in self.avios}) < len(self.avios):
            raise ValueError('cada avío va una sola vez en la devolución')
        return self


class Defecto(Estricto):
    codigo: str = Field(pattern=r'^[0-9]{10}$')
    ficha: int | None = Field(default=None, ge=1, le=9999)          # solo si el cupón lo cobraron dos
    cantidad: int = Field(gt=0, le=100_000)
    defecto: DEFECTO
    accion: Literal['reproceso', 'segunda']
    fecha: date
    observacion: str | None = Field(default=None, min_length=1, max_length=200)


def _avios(conn, orden_id: str) -> dict:
    return {'liquidacion': repo.liquidacion_avios(conn, orden_id), 'devoluciones': repo.devoluciones(conn, orden_id)}


@router.get('/ordenes/{orden_id}/avios')
def ver_liquidacion_avios(orden_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    """Liquidación de avíos de la orden: recibido, consumo estándar, merma permitida, saldo a devolver, devuelto y diferencia."""
    with transaccion(token) as conn:
        _orden_existe(conn, orden_id)
        return _avios(conn, orden_id)


@router.post('/ordenes/{orden_id}/devoluciones', status_code=201)
def devolver_avios(d: DevolucionNueva, orden_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    """Saldos de hilo y avíos devueltos al cliente con la guía del taller. No se devuelve más de lo que queda en custodia."""
    with transaccion(token) as conn:
        repo.exigir_permiso_orden(conn)
        estado = _orden_existe(conn, orden_id)
        if estado in ('cerrada', 'anulada'):
            raise ErrorNegocio(409, 'ESTADO', f'la orden está {estado}: no registra devoluciones')
        liq = {x['item_id']: x for x in repo.liquidacion_avios(conn, orden_id)}
        for a in d.avios:
            x = liq.get(a.item_id)
            if x is None or x['recibido'] == 0:
                raise ErrorNegocio(422, 'DATOS', 'solo se devuelven avíos recibidos en esta orden')
            if a.cantidad > x['recibido'] - x['devuelto']:
                raise ErrorNegocio(422, 'DATOS', f"de {x['codigo']} quedan en custodia {(x['recibido'] - x['devuelto']).normalize():f} {x['unidad']}")
        repo.crear_devolucion(conn, orden_id, {'guia': d.guia, 'fecha': d.fecha.isoformat(), 'observacion': d.observacion}, [a.model_dump() for a in d.avios])
        return _avios(conn, orden_id)


@router.post('/defectos', status_code=201)
def registrar_defecto(d: Defecto, token: str = Depends(token_actual)):
    """Defecto de calidad leído desde el cupón: queda a cargo de quien cobró ese cupón (paquete y tramo)."""
    with transaccion(token) as conn:
        repo.exigir_permiso_produccion(conn)
        x, q = _quien_cosio(conn, d.codigo, d.ficha, d.cantidad)
        repo.registrar_defecto(conn, {'orden_id': x['orden_id'], 'paquete_id': x['paquete_id'], 'tramo': x['tramo'], 'cantidad': d.cantidad,
                                      'operario_id': q['id'] if q['tipo'] == 'operario' else None, 'linea_id': q['id'] if q['tipo'] == 'modulo' else None,
                                      'defecto': d.defecto, 'accion': d.accion, 'fecha': d.fecha.isoformat(), 'observacion': d.observacion})
        return {'cupon': tickets.legible(d.codigo), 'orden': x['orden'], 'paquete': x['paquete'], 'tramo_nombre': x['tramo_nombre'], 'ficha': q['ficha'],
                'cobrador': q['nombre'], 'cantidad': d.cantidad, 'defecto': d.defecto, 'accion': d.accion}


@router.get('/calidad')
def ver_calidad(desde: date, hasta: date = Query(), token: str = Depends(token_actual)):
    """Defectos del periodo por costurero o módulo (sobre sus prendas registradas) y por tipo, separados en los de la calidad
    interna del taller y los que observó el auditor del cliente con su descuento (D-126)."""
    if hasta < desde or (hasta - desde).days > 62:
        raise ErrorNegocio(422, 'DATOS', 'el periodo va de una fecha a otra igual o posterior, de hasta dos meses')
    with transaccion(token) as conn:
        return {'desde': desde.isoformat(), 'hasta': hasta.isoformat(), **repo.calidad(conn, desde.isoformat(), hasta.isoformat())}


# ---- D-119: mano de obra directa a las órdenes ----
class Periodo(Estricto):
    periodo: str = Field(pattern=r'^[0-9]{4}-(0[1-9]|1[0-2])$')


def limites(periodo: str) -> tuple[str, str]:
    a, m = int(periodo[:4]), int(periodo[5:])
    fin = (date(a + (m == 12), m % 12 + 1, 1) - timedelta(days=1))
    return f'{periodo}-01', fin.isoformat()


@router.post('/mano-obra', status_code=201)
def imputar_mano_obra(d: Periodo, token: str = Depends(token_actual)):
    """Lleva a cada orden (libro de costos, componente mano de obra) sus cupones del periodo aún no imputados: cantidad × tarifa
    × (1 + % de cargas sociales), con los minutos estándar como cantidad, base del reparto del CIF. Cada cupón se imputa una vez."""
    desde, hasta = limites(d.periodo)
    with transaccion(token) as conn:
        repo.exigir_permiso_orden(conn)
        if not eventos.habilitado(conn, 'costos', hasta):
            raise ErrorNegocio(409, 'SIN_COSTOS', 'el módulo Costos no está activo: la mano de obra se imputa a las órdenes desde Costos')
        p = _parametros(conn)
        hoy = date.today().isoformat()
        fecha = min(hasta, hoy) if desde <= hoy else hasta
        doc, registro = repo.crear_imputacion(conn, fecha)
        if not repo.marcar_imputados(conn, doc, desde, hasta):
            raise ErrorNegocio(409, 'SIN_PENDIENTES', f'no hay cupones de destajo del periodo {d.periodo} pendientes de imputar')
        filas = repo.imputados(conn, doc)
        factor = 1 + p['cargas'] / 100
        for f in filas:
            f['cargas'] = (f['destajo'] * factor).quantize(Decimal('0.01')) - f['destajo']
            f['importe'] = f['destajo'] + f['cargas']
        costos = [{'linea': n, 'objeto_id': f['objeto_id'], 'fuente': 'destajo', 'componente': 'mano_obra', 'importe': str(f['importe']), 'cantidad': str(f['minutos'])}
                  for n, f in enumerate(filas, 1) if f['importe'] > 0]
        eventos.publicar(conn, 'confeccion.mano_obra', doc, {'costos': costos, 'glosa': f'Mano de obra directa del taller {d.periodo}'}, fecha,
                         solo=('costos', 'contabilidad'))   # D-124: destino 923101 contra 791101
        return {'registro': registro, 'periodo': d.periodo, 'cargas': p['cargas'], 'ordenes': [{k: f[k] for k in ('orden', 'cupones', 'prendas', 'minutos', 'destajo', 'cargas', 'importe')} for f in filas],
                'total': sum((f['importe'] for f in filas), Decimal('0.00'))}


# ---- Bloque 4.6: planilla semanal del destajo (D-120) ----
class AjusteNuevo(Estricto):
    ficha: int = Field(ge=1, le=8999)
    tipo: Literal['adelanto', 'descuento']
    motivo: Literal['cliente', 'otro'] | None = None          # solo descuentos: por defectos que descontó el cliente u otro
    fecha: date
    importe: Decimal = Field(gt=0, max_digits=12, decimal_places=2)
    detalle: str | None = Field(default=None, min_length=1, max_length=200)

    @model_validator(mode='after')
    def coherente(self):
        if (self.tipo == 'descuento') != (self.motivo is not None):
            raise ValueError('el descuento lleva motivo (cliente u otro); el adelanto no')
        return self


class PlanillaNueva(Estricto):
    desde: date
    hasta: date

    @model_validator(mode='after')
    def coherente(self):
        if self.hasta < self.desde or (self.hasta - self.desde).days > 30:
            raise ValueError('la planilla va de una fecha a otra igual o posterior, de hasta 31 días')
        return self


CERO = Decimal('0.00')


def _liquidar(conn, desde: str, hasta: str, planilla: str | None) -> dict:
    """Liquidación por costurero a destajo: cupones propios, parte del módulo por horas (neta de sus defectos), defectos a la
    tarifa del tramo (P-67), otros descuentos y adelantos. En la vista previa, lo pendiente hasta la fecha final."""
    ops, mods, horas = repo.operarios_destajo(conn), repo.modulos(conn), repo.horas_periodo(conn, desde, hasta)
    lineas = {i: {**o, 'horas': horas.get(i, CERO), 'cupones': 0, 'prendas': 0, 'minutos': Decimal('0.000'), 'destajo': CERO, 'parte_modulo': CERO,
                  'minutos_modulo': Decimal('0.000'), 'descuento_defectos': CERO, 'descuentos': CERO, 'adelantos': CERO} for i, o in ops.items()}
    modulo = {i: {**m, 'destajo': CERO, 'defectos': CERO, 'minutos': Decimal('0.000')} for i, m in mods.items()}
    for c in repo.cupones_por_cobrador(conn, hasta, planilla):
        if c['modulo']:
            modulo[c['cobrador']].update(destajo=c['destajo'], minutos=c['minutos'])
        elif c['cobrador'] in lineas:
            lineas[c['cobrador']].update(cupones=c['cupones'], prendas=c['prendas'], minutos=c['minutos'], destajo=c['destajo'])
    for d in repo.defectos_por_cobrador(conn, hasta, planilla):
        if d['cobrador'] in modulo:
            modulo[d['cobrador']]['defectos'] = d['importe']
        elif d['cobrador'] in lineas:
            lineas[d['cobrador']]['descuento_defectos'] = d['importe']
    for a in repo.ajustes_por_operario(conn, hasta, planilla):
        if a['cobrador'] in lineas:
            lineas[a['cobrador']].update(adelantos=a['adelantos'], descuentos=a['descuentos'])
    resumen_mod = []
    for mid, m in modulo.items():
        if not (m['destajo'] or m['defectos']):
            continue
        neto = m['destajo'] - m['defectos']
        hs = {i: x['horas'] for i, x in lineas.items() if x['linea_id'] == mid and x['horas'] > 0}
        partes, mins = calculo.repartir(neto, hs), calculo.repartir(m['minutos'], hs)
        for i in partes:
            lineas[i]['parte_modulo'], lineas[i]['minutos_modulo'] = partes[i], mins[i]
        resumen_mod.append({'ficha': m['ficha'], 'codigo': m['codigo'], 'nombre': m['nombre'], 'destajo': m['destajo'], 'defectos': m['defectos'], 'neto': neto,
                            'horas': sum(hs.values(), CERO), 'sin_horas': not hs})
    salida = []
    for i, x in sorted(lineas.items(), key=lambda kv: kv[1]['ficha']):
        if not any((x['cupones'], x['parte_modulo'], x['descuento_defectos'], x['descuentos'], x['adelantos'])):
            continue
        x['neto'] = x['destajo'] + x['parte_modulo'] - x['descuento_defectos'] - x['descuentos'] - x['adelantos']
        producidos = x['minutos'] + x['minutos_modulo']
        x['eficiencia'] = (producidos / (x['horas'] * 60) * 100).quantize(Decimal('0.1')) if x['horas'] > 0 else None
        x['minutos'] = producidos.quantize(Decimal('0.001'))
        salida.append({k: x[k] for k in ('id', 'ficha', 'codigo', 'nombre', 'dni', 'horas', 'cupones', 'prendas', 'minutos', 'destajo', 'parte_modulo',
                                          'descuento_defectos', 'descuentos', 'adelantos', 'neto', 'eficiencia')})
    return {'desde': desde, 'hasta': hasta, 'lineas': salida, 'modulos': resumen_mod, 'total': sum((max(x['neto'], CERO) for x in salida), CERO)}


def _sin_id(liq: dict) -> dict:
    return {**liq, 'lineas': [{k: v for k, v in x.items() if k not in ('id', 'modalidad', 'recuperos', 'servicio')} for x in liq['lineas']]}


@router.get('/planillas/previa')
def previa_planilla(desde: date, hasta: date = Query(), token: str = Depends(token_actual)):
    """Vista previa de la planilla: lo pendiente de pago hasta la fecha final, sin cerrarla."""
    if hasta < desde or (hasta - desde).days > 30:
        raise ErrorNegocio(422, 'DATOS', 'la planilla va de una fecha a otra igual o posterior, de hasta 31 días')
    with transaccion(token) as conn:
        repo.exigir_permiso_planilla(conn)
        return _sin_id(_liquidar(conn, desde.isoformat(), hasta.isoformat(), None))


@router.post('/planillas', status_code=201)
def cerrar_planilla(d: PlanillaNueva, token: str = Depends(token_actual)):
    """Cierra la planilla: cada cupón, defecto y ajuste queda pagado una sola vez; un neto negativo pasa como descuento a la siguiente."""
    with transaccion(token) as conn:
        repo.exigir_permiso_planilla(conn)
        ultima = repo.ultima_planilla(conn)
        if ultima and d.desde.isoformat() <= ultima:
            raise ErrorNegocio(409, 'SOLAPA', f'la planilla anterior llega al {ultima}: esta debe empezar después')
        doc, registro = repo.crear_planilla(conn, d.desde.isoformat(), d.hasta.isoformat())
        repo.marcar_planilla(conn, doc, d.hasta.isoformat())
        liq = _liquidar(conn, d.desde.isoformat(), d.hasta.isoformat(), doc)
        falta = [m['codigo'] for m in liq['modulos'] if m['sin_horas']]
        if falta:
            raise ErrorNegocio(409, 'SIN_HORAS', f"registre las horas de los integrantes del módulo {falta[0]} para repartir su destajo")
        if not liq['lineas']:
            raise ErrorNegocio(409, 'VACIA', 'no hay cupones, defectos ni ajustes pendientes hasta esa fecha')
        for x in liq['lineas']:
            if x['neto'] < 0:
                repo.crear_ajuste(conn, {'operario_id': x['id'], 'tipo': 'descuento', 'motivo': 'saldo', 'fecha': (d.hasta + timedelta(days=1)).isoformat(),
                                         'importe': -x['neto'], 'detalle': f'Saldo en contra de la planilla {registro}'})
        _modalidades(conn, doc, liq['lineas'])
        repo.guardar_lineas(conn, doc, liq['lineas'], liq['total'])
        _publicar_destajo(conn, doc, registro, d.hasta.isoformat(), liq['lineas'])
        return {'id': doc, 'registro': registro, **_sin_id(liq)}


# ---- D-130: modalidades del mercado ----
TIPO_DOC = {'honorarios': ('6', 'ruc'), 'planilla': ('1', 'dni'), 'domicilio': ('1', 'dni'), 'recibo_simple': ('1', 'dni')}


def _modalidades(conn, doc: str, lineas: list[dict]) -> None:
    """Completa cada línea con la modalidad del operario, lo que recupera adelantos anteriores y el servicio del periodo."""
    ops, rec = repo.operarios_modalidad(conn, [x['id'] for x in lineas]), repo.recuperos_por_operario(conn, doc)
    for x in lineas:
        x['modalidad'], x['recuperos'] = ops[x['id']]['modalidad'], rec.get(x['id'], CERO)
        x['servicio'] = x['neto'] + x['adelantos'] + x['recuperos']


def _tercero(conn, o: dict) -> str:
    """El operario como tercero del núcleo: por su RUC si emite recibos por honorarios, si no por su DNI."""
    tipo, campo = TIPO_DOC[o['modalidad']]
    if not o[campo]:
        raise ErrorNegocio(409, 'SIN_DOCUMENTO', f"registre el {campo.upper()} de {o['nombre']} (ficha {o['ficha']}): se paga y se contabiliza a su nombre")
    t = repo.tercero_por_documento(conn, tipo, o[campo]) or repo.crear_tercero(conn, tipo, o[campo], o['nombre'], o['modalidad'] in ('planilla', 'domicilio'))
    if o['tercero_id'] != t:
        repo.ligar_tercero(conn, o['id'], t)
    return t


def _centro(conn, fecha: str) -> str | None:
    if not eventos.habilitado(conn, 'contabilidad', fecha):
        return None
    c = (repo.parametros(conn) or {}).get('centro_costo')
    if not c:
        raise ErrorNegocio(409, 'SIN_CENTRO', 'registre en «Parámetros del taller» el centro de costo de los honorarios y recibos simples del destajo')
    return c


def _publicar_destajo(conn, doc: str, registro: str, hasta: str, lineas: list[dict]) -> None:
    """Planillas recibe el destajo de los operarios de planilla y a domicilio; Tesorería, lo que hay que pagarles; Contabilidad, el
    asiento del recibo simple (639101 contra 141201 y 469905). El recibo por honorarios se registra aparte, cuando el operario lo emite."""
    usa = [m for m in ('planillas', 'tesoreria', 'contabilidad') if eventos.habilitado(conn, m, hasta)]
    if not usa:
        return
    ops = repo.operarios_modalidad(conn, [x['id'] for x in lineas])
    destajo, carteras, asiento, cc = [], [], [], None
    s = lambda v: format(v, 'f')
    sin_planillas = [ops[x['id']]['nombre'] for x in lineas if x['modalidad'] in ('planilla', 'domicilio') and x['neto'] > 0
                     and 'tesoreria' in usa and 'planillas' not in usa]
    if sin_planillas:
        # P-111: sin Planillas, Tesorería recibiría el destajo por pagar del operario de planilla o a domicilio sin el asiento de su remuneración
        raise ErrorNegocio(409, 'SIN_PLANILLAS', f"{sin_planillas[0]} es operario de planilla: contrate Planillas o pague al operario con recibo simple")
    for x in lineas:
        o, mod = ops[x['id']], x['modalidad']
        if mod == 'honorarios' or (mod == 'recibo_simple' and not {'contabilidad', 'tesoreria'} & set(usa)) \
                or (mod in ('planilla', 'domicilio') and not {'planillas', 'tesoreria'} & set(usa)):
            continue
        t = _tercero(conn, o)
        if mod in ('planilla', 'domicilio') and 'planillas' in usa:
            destajo.append({'dni': o['dni'], 'nombre': o['nombre'], 'modalidad': mod, 'remuneracion': s(x['destajo'] + x['parte_modulo']),
                            'defectos': s(x['destajo'] + x['parte_modulo'] - x['servicio'])})
        if mod == 'recibo_simple':
            cc = cc or _centro(conn, hasta)
            por_pagar = max(x['neto'], CERO)
            if cc:
                asiento.append({'cc': cc, 'anexo': t, 'servicio': s(x['servicio']), 'aplicado': s(x['servicio'] - por_pagar), 'por_pagar': s(por_pagar)})
        if x['neto'] > 0:
            carteras.append({'lado': 'pagar', 'clase': 'destajo' if mod != 'recibo_simple' else 'recibo_simple', 'tercero_id': t, 'comprobante': registro,
                             'fecha': hasta, 'moneda': 'PEN', 'total': s(x['neto']), 'signo': 1})
    if not (destajo or carteras or asiento):
        return
    _, r = eventos.publicar(conn, 'confeccion.destajo', doc, {'destajo': destajo, 'carteras': carteras, 'lineas': asiento,
                                                               'glosa': f'Planilla de destajo {registro}'}, hasta)
    faltan = (r.get('planillas') or {}).get('sin_contrato')
    if faltan:
        raise ErrorNegocio(409, 'SIN_CONTRATO', f"{faltan[0]} no tiene contrato a destajo vigente en Planillas: regístrelo para cerrar la planilla de destajo")
    if asiento and r.get('contabilidad', {}).get('asiento_id') is None:
        raise ErrorNegocio(409, 'SIN_ASIENTO', 'el recibo simple del destajo no genera asiento con la plantilla vigente')


class Suspension(Estricto):
    anio: int = Field(ge=2020, le=2100)
    constancia: str = Field(pattern=r'^[0-9]{1,20}$')


@router.put('/operarios/{operario_id}/suspension')
def fijar_suspension(d: Suspension, operario_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    """Constancia de suspensión de retenciones de 4.ª del año: con ella no se retiene el 8 % de sus recibos por honorarios."""
    with transaccion(token) as conn:
        repo.exigir_permiso_planilla(conn)
        o = _no_existe(repo.operario(conn, operario_id), 'operario')
        if o['modalidad'] != 'honorarios':
            raise ErrorNegocio(422, 'DATOS', f"{o['nombre']} no emite recibos por honorarios")
        repo.fijar_suspension(conn, operario_id, d.anio, d.constancia)
        return repo.operario(conn, operario_id)


class ReciboHonorarios(Estricto):
    ficha: int = Field(ge=1, le=8999)
    serie: str = Field(pattern=r'^E[0-9]{3}$')
    numero: int = Field(ge=1, le=99_999_999)
    fecha: date


RETENCION_CUARTA, TOPE_RH = Decimal('0.08'), Decimal('1500.00')


@router.post('/planillas/{planilla_id}/recibos', status_code=201)
def registrar_recibo(d: ReciboHonorarios, planilla_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    """Recibo por honorarios que el operario emitió por su destajo de la planilla (D-130). Retiene el 8 % si el recibo supera
    S/ 1,500 y no hay constancia de suspensión del año. Asiento: 639101 contra 401721, 141201 (lo ya entregado) y 424101."""
    with transaccion(token) as conn:
        repo.exigir_permiso_planilla(conn)
        o = repo.operarios_por_ficha(conn, [d.ficha]).get(d.ficha)
        if o is None:
            raise ErrorNegocio(404, 'NO_EXISTE', f'no hay operario con la ficha {d.ficha}')
        lp = _no_existe(repo.linea_planilla(conn, planilla_id, o['id']), f"{o['nombre']} en esa planilla")
        if lp['modalidad'] != 'honorarios':
            raise ErrorNegocio(422, 'DATOS', f"{o['nombre']} no cobró esa planilla con recibo por honorarios")
        if lp['servicio'] <= 0:
            raise ErrorNegocio(422, 'DATOS', f"{o['nombre']} no tiene servicio que facturar en la planilla {lp['registro']}")
        if d.fecha.isoformat() < lp['hasta']:
            raise ErrorNegocio(422, 'DATOS', f"el recibo es por el servicio hasta el {lp['hasta']}: su fecha no puede ser anterior")
        if repo.recibo(conn, planilla_id, o['id']):
            raise ErrorNegocio(409, 'DUPLICADO', f"ya se registró el recibo de {o['nombre']} por la planilla {lp['registro']}")
        if repo.recibo_repetido(conn, o['id'], d.serie, d.numero):
            raise ErrorNegocio(409, 'DUPLICADO', f"el recibo {d.serie}-{d.numero} de {o['nombre']} ya está registrado")
        op = repo.operarios_modalidad(conn, [o['id']])[o['id']]
        t = _tercero(conn, op)
        servicio = lp['servicio']
        retencion = (servicio * RETENCION_CUARTA).quantize(Decimal('0.01')) if servicio > TOPE_RH and not repo.suspendido(conn, o['id'], d.fecha.year) else CERO
        por_pagar = max(max(lp['neto'], CERO) - retencion, CERO)
        falta = max(retencion - max(lp['neto'], CERO), CERO)          # lo ya entregado excede lo que corresponde tras la retención
        fecha = d.fecha.isoformat()
        cc = _centro(conn, fecha)
        doc, registro = repo.crear_documento(conn, 'RHD', fecha, t)
        repo.crear_recibo(conn, {'planilla': planilla_id, 'operario': o['id'], 'documento': doc, 'serie': d.serie, 'numero': d.numero, 'fecha': fecha,
                                 'importe': servicio, 'retencion': retencion})
        if falta:
            repo.crear_ajuste(conn, {'operario_id': o['id'], 'tipo': 'descuento', 'motivo': 'saldo', 'fecha': fecha, 'importe': falta,
                                     'detalle': f'Retención de 4.ª del recibo {d.serie}-{d.numero} no cubierta'})
        s = lambda v: format(v, 'f')
        comprobante = f'RH {d.serie}-{d.numero}'
        datos = {'lineas': [{'cc': cc, 'anexo': t, 'servicio': s(servicio), 'retencion': s(retencion), 'aplicado': s(servicio - retencion - por_pagar),
                             'por_pagar': s(por_pagar)}] if cc else [],
                 'cartera': {'lado': 'pagar', 'tercero_id': t, 'comprobante': comprobante, 'fecha': fecha, 'moneda': 'PEN', 'total': s(por_pagar), 'signo': 1,
                             'honorarios': True} if por_pagar > 0 else None,
                 'glosa': f"{comprobante} · {o['nombre']} · planilla {lp['registro']}"[:200]}
        _, r = eventos.publicar(conn, 'confeccion.honorarios', doc, datos, fecha)
        if cc and r.get('contabilidad', {}).get('asiento_id') is None:
            raise ErrorNegocio(409, 'SIN_ASIENTO', 'el recibo por honorarios no genera asiento con la plantilla vigente')
        return {**repo.recibo(conn, planilla_id, o['id']), 'por_pagar': por_pagar, 'asiento_id': r.get('contabilidad', {}).get('asiento_id')}


@router.get('/planillas/{planilla_id}/recibos')
def recibos_pendientes(planilla_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    """Operarios con recibo por honorarios de la planilla que aún no lo emiten: Tesorería no puede pagarles todavía."""
    with transaccion(token) as conn:
        repo.exigir_permiso_planilla(conn)
        _no_existe(repo.planilla(conn, planilla_id), 'planilla')
        return repo.honorarios_sin_recibo(conn, planilla_id)


@router.get('/riesgo-laboral')
def riesgo_laboral(hasta: date, token: str = Depends(token_actual)):
    """Operarios con recibo por honorarios o recibo simple con asistencia o destajo en 3 o más meses seguidos (D-130): riesgo de que
    SUNAFIL o SUNAT los considere dependientes. Costo estimado de pasarlos a planilla: EsSalud 9 % más 2 gratificaciones, CTS y
    vacaciones del régimen general sobre el servicio del tramo (aprox. 9 % + 16.67 % + 9.72 % + 8.33 %)."""
    with transaccion(token) as conn:
        repo.exigir_permiso_planilla(conn)
        factor = Decimal('0.4372')
        return [{**r, 'costo_estimado': (r['servicio'] * factor).quantize(Decimal('0.01'))} for r in repo.riesgo_dependencia(conn, hasta.isoformat())]


@router.get('/planillas')
def listar_planillas(token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        repo.exigir_permiso_planilla(conn)
        return repo.planillas(conn)


@router.get('/planillas/{planilla_id}')
def detalle_planilla(planilla_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        repo.exigir_permiso_planilla(conn)
        return _no_existe(repo.planilla(conn, planilla_id), 'planilla')


@router.get('/planillas/{planilla_id}/boletas')
def boletas_planilla(planilla_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    """PDF A4 con la boleta de pago del destajo de cada costurero, para su firma de conformidad."""
    with transaccion(token) as conn:
        repo.exigir_permiso_planilla(conn)
        p = _no_existe(repo.planilla(conn, planilla_id), 'planilla')
        empresa = repo.empresa_actual(conn)
        return Response(content=tickets.boletas(empresa, p), media_type='application/pdf',
                        headers={'Content-Disposition': f'inline; filename="boletas_{p["registro"]}.pdf"', 'Cache-Control': 'no-store'})


@router.get('/ajustes')
def listar_ajustes(pendientes: bool = True, token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        repo.exigir_permiso_planilla(conn)
        return repo.ajustes(conn, pendientes)


@router.post('/ajustes', status_code=201)
def registrar_ajuste(d: AjusteNuevo, token: str = Depends(token_actual)):
    """Adelanto entregado al costurero o descuento (defectos que descontó el cliente, u otro); se liquida en la planilla siguiente."""
    with transaccion(token) as conn:
        repo.exigir_permiso_planilla(conn)
        o = repo.operarios_por_ficha(conn, [d.ficha]).get(d.ficha)
        if o is None:
            raise ErrorNegocio(404, 'NO_EXISTE', f'no hay operario con la ficha {d.ficha}')
        if d.ficha not in {x['ficha'] for x in repo.operarios_destajo(conn).values()}:
            raise ErrorNegocio(422, 'DATOS', f"{o['nombre']} no trabaja a destajo: sus adelantos y descuentos van en la planilla general")
        fecha, doc = d.fecha.isoformat(), None
        if d.tipo == 'adelanto' and eventos.habilitado(conn, 'tesoreria', fecha):
            # D-130: el adelanto sale por Tesorería (cargo 141201 al pagarlo) y la planilla lo descuenta
            t = _tercero(conn, repo.operarios_modalidad(conn, [o['id']])[o['id']])
            doc, registro = repo.crear_documento(conn, 'ADC', fecha, t)
            eventos.publicar(conn, 'confeccion.adelanto', doc, {'cartera': {'lado': 'pagar', 'clase': 'destajo', 'tercero_id': t, 'comprobante': registro,
                                                                           'fecha': fecha, 'moneda': 'PEN', 'total': format(d.importe, 'f'), 'signo': 1},
                                                               'glosa': f"Adelanto a {o['nombre']}"[:200]}, fecha, solo=('tesoreria',))
        return repo.crear_ajuste(conn, {'operario_id': o['id'], 'tipo': d.tipo, 'motivo': d.motivo or 'adelanto', 'fecha': fecha,
                                        'importe': d.importe, 'detalle': d.detalle, 'documento_id': doc})


# ---- Bloque 4.3c: reposición de piezas (D-121) ----
class LineaReposicion(Estricto):
    paquete: int = Field(ge=1, le=999)
    pieza: str = Field(min_length=1, max_length=30)
    motivo: Literal['fallada', 'faltante']
    cantidad: int = Field(gt=0, le=100_000)


class ReposicionNueva(Estricto):
    fecha: date
    observacion: str | None = Field(default=None, min_length=1, max_length=300)
    lineas: list[LineaReposicion] = Field(min_length=1, max_length=500)

    @model_validator(mode='after')
    def coherente(self):
        for x in self.lineas:
            x.pieza = x.pieza.strip().upper()
        if len({(x.paquete, x.pieza, x.motivo) for x in self.lineas}) < len(self.lineas):
            raise ValueError('cada paquete, pieza y motivo va una sola vez')
        return self


class LlegadaReposicion(Estricto):
    linea: int = Field(ge=1, le=500)
    cantidad: int = Field(gt=0, le=100_000)


class EntregaReposicion(Estricto):
    guia: str = Field(pattern=r'^[A-Za-z0-9]{4}-[0-9]{1,8}$')
    fecha: date
    lineas: list[LlegadaReposicion] = Field(min_length=1, max_length=500)

    @model_validator(mode='after')
    def coherente(self):
        self.guia = self.guia.upper()
        if len({x.linea for x in self.lineas}) < len(self.lineas):
            raise ValueError('cada línea va una sola vez')
        return self


ABIERTA = ('recibida', 'en_proceso', 'en_auditoria', 'observada')


@router.post('/ordenes/{orden_id}/reposiciones', status_code=201)
def pedir_reposicion(d: ReposicionNueva, orden_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    """Pide al cliente la reposición de piezas falladas en la recepción o faltantes detectadas después; la faltante resta del paquete en el acto."""
    with transaccion(token) as conn:
        repo.exigir_permiso_orden(conn)
        estado = _orden_existe(conn, orden_id)
        if estado not in ABIERTA:
            raise ErrorNegocio(409, 'ESTADO', f'la orden está {estado.replace("_", " ")}: no pide reposiciones')
        paq = repo.paquetes_orden(conn, orden_id)
        pedidas = {}
        lineas = []
        for x in d.lineas:
            p = paq.get(x.paquete)
            if p is None:
                raise ErrorNegocio(422, 'DATOS', f'el paquete {x.paquete} no es de esta orden')
            if x.motivo == 'fallada':
                pedidas[x.paquete] = pedidas.get(x.paquete, 0) + x.cantidad
                libre = p['falladas'] - p['falladas_pedidas'] - pedidas[x.paquete] + x.cantidad
                if x.cantidad > libre:
                    raise ErrorNegocio(422, 'DATOS', f'el paquete {x.paquete} tiene {libre} prendas falladas sin pedir')
            elif x.cantidad > p['recibidas'] - p['falladas'] - p['faltantes']:
                raise ErrorNegocio(422, 'DATOS', f"el paquete {x.paquete} tiene {p['recibidas'] - p['falladas'] - p['faltantes']} prendas útiles: no pueden faltar más")
            else:
                p['faltantes'] += x.cantidad
            lineas.append({'p': p['id'], 'pieza': x.pieza, 'motivo': x.motivo, 'cantidad': x.cantidad})
        rid = repo.crear_reposicion(conn, orden_id, d.fecha.isoformat(), d.observacion, lineas)
        return {**repo.reposicion_cabecera(conn, rid), **repo.reposicion(conn, rid)}


@router.get('/ordenes/{orden_id}/reposiciones')
def ver_reposiciones(orden_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        _orden_existe(conn, orden_id)
        return repo.reposiciones(conn, orden_id)


@router.post('/reposiciones/{reposicion_id}/entregas', status_code=201)
def recibir_reposicion(d: EntregaReposicion, reposicion_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    """Llegada de piezas repuestas con la guía del cliente: suma a las prendas útiles de cada paquete."""
    with transaccion(token) as conn:
        repo.exigir_permiso_orden(conn)
        cab = _no_existe(repo.reposicion_cabecera(conn, reposicion_id), 'solicitud de reposición')
        lineas = repo.lineas_reposicion(conn, reposicion_id)
        for x in d.lineas:
            ln = lineas.get(x.linea)
            if ln is None:
                raise ErrorNegocio(422, 'DATOS', f'la línea {x.linea} no es de la solicitud {cab["registro"]}')
            if x.cantidad > ln['solicitada'] - ln['recibida']:
                raise ErrorNegocio(422, 'DATOS', f"a la línea {x.linea} le faltan {ln['solicitada'] - ln['recibida']} piezas")
        repo.recibir_reposicion(conn, reposicion_id, d.guia, d.fecha.isoformat(), [{'linea': x.linea, 'cantidad': x.cantidad, 'paquete_id': lineas[x.linea]['paquete_id']} for x in d.lineas])
        return {**cab, **repo.reposicion(conn, reposicion_id)}


@router.get('/reposiciones/{reposicion_id}/pdf')
def pdf_reposicion(reposicion_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    """Solicitud de reposición en PDF para enviarla al cliente."""
    with transaccion(token) as conn:
        cab = _no_existe(repo.reposicion_cabecera(conn, reposicion_id), 'solicitud de reposición')
        return Response(content=tickets.solicitud_reposicion(repo.empresa_actual(conn), {**cab, **repo.reposicion(conn, reposicion_id)}), media_type='application/pdf',
                        headers={'Content-Disposition': f'inline; filename="reposicion_{cab["registro"]}.pdf"', 'Cache-Control': 'no-store'})



def _quien_cosio(conn, codigo: str, ficha: int | None, cantidad: int) -> tuple[dict, dict]:
    """Cupón (paquete y tramo) y quién lo cobró; si lo cobraron dos se exige la ficha; los defectos no pasan de lo cosido."""
    leido = calculo.leer_cupon(codigo)
    if leido is None:
        raise ErrorNegocio(422, 'CODIGO', f'el código {codigo} está mal digitado: revise los números')
    x = repo.cupon(conn, *leido)
    if x is None:
        raise ErrorNegocio(404, 'NO_EXISTE', f'el cupón {tickets.legible(codigo)} no es de una orden abierta, o su paquete o tramo no existe')
    quienes = repo.cosido_por(conn, x['paquete_id'], x['tramo'])
    if not quienes:
        raise ErrorNegocio(409, 'SIN_COBRO', f'el cupón {tickets.legible(codigo)} aún no está registrado: no se sabe quién lo cosió')
    if ficha is None and len(quienes) > 1:
        raise ErrorNegocio(422, 'DATOS', 'el cupón lo cobraron ' + ' y '.join(f"{q['nombre']} (ficha {q['ficha']})" for q in quienes) + ': indique la ficha')
    q = quienes[0] if ficha is None else next((q for q in quienes if q['ficha'] == ficha), None)
    if q is None:
        raise ErrorNegocio(422, 'DATOS', f'la ficha {ficha} no cobró el cupón {tickets.legible(codigo)}')
    if cantidad > q['cantidad'] - repo.defectos_de(conn, x['paquete_id'], x['tramo'], q['id']):
        raise ErrorNegocio(422, 'DATOS', f"{q['nombre']} cosió {q['cantidad']} prendas de ese cupón: los defectos no pueden pasar de esa cantidad")
    return x, q


# ---- Bloque 4.7: auditoría del cliente, salida de prendas y factura (D-122) ----
class DefectoCliente(Estricto):
    codigo: str = Field(pattern=r'^[0-9]{10}$')
    ficha: int | None = Field(default=None, ge=1, le=9999)
    cantidad: int = Field(gt=0, le=100_000)
    defecto: DEFECTO
    accion: Literal['reproceso', 'segunda']
    importe_cliente: Decimal | None = Field(default=None, gt=0, max_digits=12, decimal_places=2)   # lo que descuenta el cliente (P-67)


class Auditoria(Estricto):
    fecha: date
    auditor: str = Field(min_length=1, max_length=80)
    muestra: int = Field(gt=0, le=100_000)
    resultado: Literal['aprobada', 'observada']
    observacion: str | None = Field(default=None, min_length=1, max_length=300)
    defectos: list[DefectoCliente] = Field(default=[], max_length=200)


class LineaSalida(Estricto):
    color: str = Field(min_length=1, max_length=40)
    talla: str = Field(min_length=1, max_length=8)
    cantidad: int = Field(gt=0, le=1_000_000)


class Salida(Estricto):
    guia: str = Field(pattern=r'^[A-Za-z0-9]{4}-[0-9]{1,8}$')
    emisor: Literal['taller', 'cliente']
    fecha: date
    recibe: str | None = Field(default=None, min_length=1, max_length=80)
    lineas: list[LineaSalida] = Field(min_length=1, max_length=400)

    @model_validator(mode='after')
    def coherente(self):
        self.guia = self.guia.upper()
        for x in self.lineas:
            x.color, x.talla = x.color.strip().upper(), x.talla.strip().upper()
        if len({(x.color, x.talla) for x in self.lineas}) < len(self.lineas):
            raise ValueError('cada color y talla va una sola vez')
        return self


class FacturaOrden(Estricto):
    documento_id: str = Field(pattern=UUID_RE)
    prendas: int = Field(gt=0, le=1_000_000)


def _entrega(conn, orden_id: str) -> dict:
    saldo = repo.saldo_salida(conn, orden_id)
    for x in saldo:
        x['por_despachar'] = x['utiles'] - x['despachadas']
    f = repo.facturas(conn, orden_id)
    return {'estado': repo.estado_orden(conn, orden_id), 'auditorias': repo.auditorias(conn, orden_id), 'salidas': [{k: v for k, v in s.items() if k != 'id'} for s in repo.salidas(conn, orden_id)],
            'saldo': saldo, 'facturas': f, 'prendas': {'utiles': sum(x['utiles'] for x in saldo), 'despachadas': sum(x['despachadas'] for x in saldo),
                                                       'facturadas': sum(x['prendas'] for x in f)}}


@router.get('/ordenes/{orden_id}/entrega')
def ver_entrega(orden_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    """Auditorías del cliente, salidas de prendas, saldo por despachar por color y talla, y facturas de la orden."""
    with transaccion(token) as conn:
        _orden_existe(conn, orden_id)
        return _entrega(conn, orden_id)


@router.post('/ordenes/{orden_id}/auditorias', status_code=201)
def registrar_auditoria(d: Auditoria, orden_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    """Resultado de la auditoría del cliente. Sus defectos quedan a cargo de quien cosió el cupón; si el cliente descuenta, ese
    importe es el que la planilla descuenta al costurero (P-67). Aprobada: las prendas pueden salir; observada: a reproceso."""
    with transaccion(token) as conn:
        repo.exigir_permiso_orden(conn)
        estado = _orden_existe(conn, orden_id)
        if estado not in ('en_proceso', 'en_auditoria', 'observada'):
            raise ErrorNegocio(409, 'ESTADO', f'la orden está {estado.replace("_", " ")}: la auditoría va con la costura en proceso u observada')
        aid = repo.crear_auditoria(conn, orden_id, {'fecha': d.fecha.isoformat(), 'auditor': d.auditor, 'muestra': d.muestra, 'resultado': d.resultado, 'observacion': d.observacion})
        for f in d.defectos:
            x, q = _quien_cosio(conn, f.codigo, f.ficha, f.cantidad)
            if x['orden_id'] != orden_id:
                raise ErrorNegocio(422, 'DATOS', f'el cupón {tickets.legible(f.codigo)} es de la orden {x["orden"]}')
            repo.registrar_defecto(conn, {'orden_id': orden_id, 'paquete_id': x['paquete_id'], 'tramo': x['tramo'], 'cantidad': f.cantidad,
                                          'operario_id': q['id'] if q['tipo'] == 'operario' else None, 'linea_id': q['id'] if q['tipo'] == 'modulo' else None,
                                          'defecto': f.defecto, 'accion': f.accion, 'fecha': d.fecha.isoformat(), 'observacion': f'Auditoría del cliente: {d.auditor}'[:200],
                                          'origen': 'cliente', 'importe_cliente': f.importe_cliente, 'auditoria_id': aid})
        repo.fijar_estado(conn, orden_id, d.resultado)
        return _entrega(conn, orden_id)


@router.post('/ordenes/{orden_id}/salidas', status_code=201)
def registrar_salida(d: Salida, orden_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    """Salida de prendas cuando el cliente las recoge: solo con la auditoría aprobada y sin pasar de las útiles por color y talla."""
    with transaccion(token) as conn:
        repo.exigir_permiso_orden(conn)
        estado = _orden_existe(conn, orden_id)
        if estado != 'aprobada':
            raise ErrorNegocio(409, 'ESTADO', f'la orden está {estado.replace("_", " ")}: las prendas salen solo con la auditoría del cliente aprobada')
        saldo = {(x['color'], x['talla']): x['utiles'] - x['despachadas'] for x in repo.saldo_salida(conn, orden_id)}
        for x in d.lineas:
            if (x.color, x.talla) not in saldo:
                raise ErrorNegocio(422, 'DATOS', f'el color {x.color} talla {x.talla} no está en la orden')
            if x.cantidad > saldo[(x.color, x.talla)]:
                raise ErrorNegocio(422, 'DATOS', f'de {x.color} {x.talla} quedan {saldo[(x.color, x.talla)]} prendas por despachar')
        repo.crear_salida(conn, orden_id, {'guia': d.guia, 'emisor': d.emisor, 'fecha': d.fecha.isoformat(), 'recibe': d.recibe}, [x.model_dump() for x in d.lineas])
        if sum(saldo.values()) == sum(x.cantidad for x in d.lineas):
            repo.fijar_estado(conn, orden_id, 'despachada')
        r = repo.requerimiento_de_orden(conn, orden_id)
        if r:                                                              # D-147: Comercial sigue lo despachado de su pedido
            despachadas = sum(x['despachadas'] for x in repo.saldo_salida(conn, orden_id))
            eventos.publicar(conn, 'confeccion.pedido', orden_id, {'pedido': {**r, 'despachadas': despachadas}}, d.fecha.isoformat(), solo=('comercial',))
        return _entrega(conn, orden_id)


@router.post('/ordenes/{orden_id}/facturas', status_code=201)
def vincular_factura(d: FacturaOrden, orden_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    """Vincula a la orden la factura del servicio registrada en Ventas, con las prendas que factura; facturado todo lo despachado, la orden queda facturada."""
    with transaccion(token) as conn:
        repo.exigir_permiso_orden(conn)
        estado = _orden_existe(conn, orden_id)
        if estado not in ('aprobada', 'despachada'):
            raise ErrorNegocio(409, 'ESTADO', f'la orden está {estado.replace("_", " ")}: se factura lo despachado')
        doc = repo.documento_venta(conn, d.documento_id)
        o = repo.orden(conn, orden_id)
        if doc is None or doc['tipo'] not in ('FV', 'BV') or doc['estado'] != 'confirmado':
            raise ErrorNegocio(422, 'DATOS', 'el documento no es una factura o boleta de venta confirmada')
        if doc['tercero_id'] != o['cliente_id']:
            raise ErrorNegocio(422, 'DATOS', f"el comprobante {doc['registro']} no es del cliente {o['cliente']}")
        e = _entrega(conn, orden_id)
        libres = e['prendas']['despachadas'] - e['prendas']['facturadas']
        if d.prendas > libres:
            raise ErrorNegocio(422, 'DATOS', f'quedan {libres} prendas despachadas sin facturar')
        repo.vincular_factura(conn, orden_id, d.documento_id, d.prendas)
        if estado == 'despachada' and d.prendas == libres:
            repo.fijar_estado(conn, orden_id, 'facturada')
        return _entrega(conn, orden_id)


# ---- Bloque 4.8: cierre de la orden con su costeo final y tablero del taller (D-125) ----
class Cierre(Estricto):
    fecha: date
    observacion: str | None = Field(default=None, min_length=1, max_length=300)


def _costeo(c: dict) -> dict:
    """Costo real por componente contra el ingreso (prendas facturadas × precio) y contra el costo presupuestado de la cotización."""
    costo = {k: c[k] for k in ('material', 'mano_obra', 'servicio', 'cif_variable', 'cif_fijo')}
    total = sum(costo.values(), Decimal('0.00'))
    margen = c['ingreso'] - total
    return {'registro': c['registro'], 'fecha': c['fecha'], 'observacion': c['observacion'],
            'prendas': {'pedidas': c['prendas_pedidas'], 'utiles': c['prendas_utiles'], 'despachadas': c['prendas_despachadas'], 'facturadas': c['prendas_facturadas']},
            'precio': c['precio'], 'ingreso': c['ingreso'], 'costo': {**costo, 'total': total},
            'costo_prenda': (total / c['prendas_utiles']).quantize(Decimal('0.0001')) if c['prendas_utiles'] else None,
            'costo_presupuesto': c['costo_presupuesto'], 'variacion': c['costo_presupuesto'] - total,
            'margen': margen, 'margen_porcentaje': (margen * 100 / c['ingreso']).quantize(Decimal('0.01')) if c['ingreso'] else None}


@router.get('/ordenes/{orden_id}/cierre')
def ver_cierre(orden_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    """Costeo final de la orden cerrada."""
    with transaccion(token) as conn:
        _orden_existe(conn, orden_id)
        c = repo.cierre(conn, orden_id)
        if c is None:
            raise ErrorNegocio(404, 'NO_EXISTE', 'la orden aún no está cerrada')
        return _costeo(c)


@router.post('/ordenes/{orden_id}/cierre', status_code=201)
def cerrar_orden(d: Cierre, orden_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    """Cierre de la orden facturada: con la mano de obra imputada y el CIF de sus meses repartido, Costos cierra la orden y devuelve
    su costo real. Si quedan avíos sin devolver al cliente se exige una observación. Sin asiento: el destino se hizo mes a mes (D-124)."""
    with transaccion(token) as conn:
        repo.exigir_permiso_orden(conn)
        estado = _orden_existe(conn, orden_id)
        if estado != 'facturada':
            raise ErrorNegocio(409, 'ESTADO', f'la orden está {estado.replace("_", " ")}: se cierra facturada')
        if n := repo.mano_obra_pendiente(conn, orden_id):
            raise ErrorNegocio(409, 'MANO_OBRA', f'{n} cupones de la orden no están imputados: impute la mano de obra de su mes antes de cerrar')
        pendientes = [f"{x['codigo']} ({x['saldo'] - x['devuelto']:.4f} {x['unidad']})" for x in repo.liquidacion_avios(conn, orden_id) if x['diferencia'] < 0]
        if pendientes and d.observacion is None:
            raise ErrorNegocio(409, 'AVIOS', 'quedan avíos por devolver al cliente: ' + ', '.join(pendientes) + '; devuélvalos o indique en la observación por qué')
        o = repo.orden(conn, orden_id)
        utiles = _entrega(conn, orden_id)['prendas']['utiles']
        if utiles < o['prendas'] and d.observacion is None:   # D-126: el cliente no envió todo el corte o hubo falladas sin reponer
            raise ErrorNegocio(409, 'PRENDAS', f"la orden pidió {o['prendas']:,} prendas y quedaron {utiles:,} útiles: indique en la observación por qué se cierra así")
        doc = repo.crear_cierre(conn, orden_id, d.fecha.isoformat())
        _, r = eventos.publicar(conn, 'confeccion.cierre', doc, {'cierre': {'objeto_id': o['objeto_costo_id']}, 'glosa': f"Cierre de la orden {o['registro']}"},
                                d.fecha.isoformat(), solo=('costos',))
        costo = {k: Decimal(str(v)) for k, v in r['costos']['costo'].items()}
        e = _entrega(conn, orden_id)
        repo.registrar_cierre(conn, {'orden_id': orden_id, 'documento_id': doc, 'fecha': d.fecha.isoformat(), 'prendas_pedidas': o['prendas'],
                                     'prendas_utiles': e['prendas']['utiles'], 'prendas_despachadas': e['prendas']['despachadas'], 'prendas_facturadas': e['prendas']['facturadas'],
                                     'precio': o['precio'], 'ingreso': (o['precio'] * e['prendas']['facturadas']).quantize(Decimal('0.01')),
                                     'costo_presupuesto': (o['costo_prenda'] * e['prendas']['utiles']).quantize(Decimal('0.01')),
                                     **{k: costo.get(k, Decimal('0.00')) for k in ('material', 'mano_obra', 'servicio', 'cif_variable', 'cif_fijo')},
                                     'observacion': d.observacion})
        repo.fijar_estado(conn, orden_id, 'cerrada')
        return _costeo(repo.cierre(conn, orden_id))


@router.get('/tablero')
def tablero(fecha: date = Query(default=None), token: str = Depends(token_actual)):
    """Lo que ve el dueño del taller: órdenes en curso con su avance contra la entrega, producción de los últimos 7 días por línea,
    destajo por pagar, avíos por devolver y órdenes cerradas del mes con su margen."""
    hoy = fecha or date.today()
    with transaccion(token) as conn:
        ordenes, avios = [], []
        for o in repo.tablero_ordenes(conn):
            requerido = o['utiles'] * o['minutos_prenda']
            avance = min(Decimal('100'), (o['minutos_cosidos'] * 100 / requerido).quantize(Decimal('0.1'))) if requerido else Decimal('0.0')
            plazo = (o['fecha_entrega'] - o['fecha_recepcion']).days
            transcurrido = Decimal(min(100, max(0, (hoy - o['fecha_recepcion']).days * 100 // plazo))) if plazo else Decimal(100 if hoy >= o['fecha_entrega'] else 0)
            if o['estado'] in ('despachada', 'facturada'):
                situacion = 'entregada'
            elif hoy > o['fecha_entrega']:
                situacion = 'atrasada'
            elif o['estado'] != 'registrada' and avance < transcurrido:
                situacion = 'en_riesgo'
            else:
                situacion = 'a_tiempo'
            ordenes.append({'registro': o['registro'], 'cliente': o['cliente'], 'modelo': o['modelo'], 'estado': o['estado'], 'fecha_entrega': o['fecha_entrega'].isoformat(),
                            'prendas': o['prendas'], 'utiles': o['utiles'], 'despachadas': o['despachadas'], 'avance': avance, 'plazo_transcurrido': transcurrido,
                            'situacion': situacion})
            falta = [x['codigo'] for x in repo.liquidacion_avios(conn, o['id']) if x['diferencia'] < 0]
            if falta and o['estado'] in ('despachada', 'facturada'):
                avios.append({'registro': o['registro'], 'cliente': o['cliente'], 'avios': falta})
        mes = hoy.replace(day=1)
        return {'fecha': hoy.isoformat(), 'ordenes': ordenes, 'produccion': repo.tablero_produccion(conn, (hoy - timedelta(days=6)).isoformat(), hoy.isoformat()),
                'destajo_por_pagar': repo.destajo_por_pagar(conn), 'avios_por_devolver': avios,
                'cerradas_mes': [{**c, 'margen': c['ingreso'] - c['costo']} for c in repo.cerradas(conn, mes.isoformat(), hoy.isoformat())]}


# ---- D-135: taller externo con RUC ligado a la orden ----
class Subcontrato(Estricto):
    ruc: str = Field(pattern=r'^(10|15|17|20)[0-9]{9}$')
    servicio: str = Field(min_length=3, max_length=80)
    precio: Decimal = Field(gt=0, max_digits=12, decimal_places=4)


class EnvioTaller(Estricto):
    fecha: date
    cantidad: int = Field(ge=1, le=1_000_000)
    guia: str | None = Field(default=None, pattern=r'^[A-Z0-9]{1,4}-[0-9]{1,8}$')


class RecepcionTaller(Estricto):
    fecha: date
    buenas: int = Field(ge=0, le=1_000_000)
    defectuosas: int = Field(default=0, ge=0, le=1_000_000)
    guia: str | None = Field(default=None, pattern=r'^[A-Z0-9]{1,4}-[0-9]{1,8}$')

    @model_validator(mode='after')
    def con_prendas(self):
        if self.buenas + self.defectuosas == 0:
            raise ValueError('la recepción lleva al menos una prenda')
        return self


def _control_subcontratos(conn, orden_id: str) -> dict:
    """Prendas enviadas, devueltas y en poder de cada taller; valor recibido al precio pactado frente a lo que el taller facturó."""
    subs = []
    for s in repo.subcontratos(conn, orden_id):
        en_taller = s['enviadas'] - s['recibidas'] - s['defectuosas']
        subs.append({**s, 'en_taller': en_taller, 'valor_recibido': (s['precio'] * s['recibidas']).quantize(Decimal('0.01')),
                     'movimientos': repo.movimientos_subcontrato(conn, s['id'])})
    facturas = repo.facturas_servicio(conn, orden_id)
    talleres = []
    for ruc in dict.fromkeys([s['ruc'] for s in subs] + [f['ruc'] for f in facturas]):
        mios, fact = [s for s in subs if s['ruc'] == ruc], [f for f in facturas if f['ruc'] == ruc]
        recibido = sum((s['valor_recibido'] for s in mios), Decimal('0.00'))
        facturado = sum((f['importe'] for f in fact), Decimal('0.00'))
        cantidad = sum((f['cantidad'] for f in fact), Decimal('0'))
        recibidas = sum(s['recibidas'] for s in mios)
        alertas = []
        if not mios:
            alertas.append('factura de un taller sin servicio registrado en la orden')
        if facturado > recibido:
            alertas.append(f'facturó S/ {facturado - recibido:,.2f} más que lo recibido al precio pactado')
        if cantidad > recibidas and mios:
            q = cantidad.to_integral() if cantidad == cantidad.to_integral() else cantidad.normalize()
            alertas.append(f'facturó {q:f} prendas y devolvió {recibidas} buenas')
        if sum(s['en_taller'] for s in mios):
            alertas.append(f"tiene {sum(s['en_taller'] for s in mios)} prendas de la orden en su poder")
        talleres.append({'ruc': ruc, 'taller': (mios or fact)[0]['taller'], 'recibidas': recibidas, 'valor_recibido': recibido, 'facturado': facturado,
                         'por_facturar': max(recibido - facturado, Decimal('0.00')), 'alertas': alertas})
    return {'subcontratos': subs, 'talleres': talleres, 'facturas': facturas}


@router.get('/ordenes/{orden_id}/subcontratos')
def ver_subcontratos(orden_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        _orden_existe(conn, orden_id)
        return _control_subcontratos(conn, orden_id)


@router.post('/ordenes/{orden_id}/subcontratos', status_code=201)
def crear_subcontrato(d: Subcontrato, orden_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    """Servicio de la orden que hace un taller externo con RUC, a un precio por prenda; su factura se registra en Compras con la orden como objeto de costo."""
    with transaccion(token) as conn:
        repo.exigir_permiso_orden(conn)
        estado = _orden_existe(conn, orden_id)
        if estado in ('cerrada', 'anulada'):
            raise ErrorNegocio(409, 'ESTADO', f'la orden está {estado}')
        t = repo.tercero_por_documento(conn, '6', d.ruc)
        if t is None:
            raise ErrorNegocio(404, 'NO_EXISTE', f'no hay un proveedor con RUC {d.ruc}: regístrelo en Terceros')
        if repo.subcontrato_repetido(conn, orden_id, t, d.servicio):
            raise ErrorNegocio(409, 'DUPLICADO', f'la orden ya tiene el servicio «{d.servicio}» con ese taller')
        repo.crear_subcontrato(conn, orden_id, t, d.servicio, d.precio)
        return _control_subcontratos(conn, orden_id)


def _subcontrato(conn, i: str) -> dict:
    s = repo.subcontrato(conn, i)
    if s is None:
        raise ErrorNegocio(404, 'NO_EXISTE', 'servicio de taller externo inexistente')
    estado = repo.estado_orden(conn, s['orden_id'])
    if estado in ('cerrada', 'anulada'):
        raise ErrorNegocio(409, 'ESTADO', f'la orden está {estado}')
    return s


@router.post('/subcontratos/{subcontrato_id}/envios', status_code=201)
def enviar_al_taller(d: EnvioTaller, subcontrato_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    """Prendas que salen al taller externo (con su guía); no pasan de las prendas de la orden."""
    with transaccion(token) as conn:
        repo.exigir_permiso_orden(conn)
        s = _subcontrato(conn, subcontrato_id)
        total = repo.prendas_orden(conn, s['orden_id'])
        if s['enviadas'] + d.cantidad > total:
            raise ErrorNegocio(422, 'DATOS', f"la orden tiene {total} prendas y ya se enviaron {s['enviadas']} a {s['taller']} para {s['servicio']}")
        repo.crear_movimiento_subcontrato(conn, subcontrato_id, 'envio', d.fecha.isoformat(), d.cantidad, 0, d.guia)
        return _control_subcontratos(conn, s['orden_id'])


@router.post('/subcontratos/{subcontrato_id}/recepciones', status_code=201)
def recibir_del_taller(d: RecepcionTaller, subcontrato_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    """Prendas que devuelve el taller externo, buenas y defectuosas; no pasan de las que tiene en su poder."""
    with transaccion(token) as conn:
        repo.exigir_permiso_orden(conn)
        s = _subcontrato(conn, subcontrato_id)
        en_taller = s['enviadas'] - s['recibidas'] - s['defectuosas']
        if d.buenas + d.defectuosas > en_taller:
            raise ErrorNegocio(422, 'DATOS', f"{s['taller']} tiene {en_taller} prendas de la orden en su poder")
        repo.crear_movimiento_subcontrato(conn, subcontrato_id, 'recepcion', d.fecha.isoformat(), d.buenas, d.defectuosas, d.guia)
        return _control_subcontratos(conn, s['orden_id'])


# ---- Bloque 4.3b: OC del cliente y hoja de especificaciones de la orden (D-143) ----
class Medida(Estricto):
    punto: str = Field(min_length=1, max_length=60)
    tolerancia: Decimal = Field(ge=0, le=20, max_digits=6, decimal_places=2)
    valores: dict[str, Decimal] = Field(min_length=1, max_length=20)        # talla → centímetros

    @model_validator(mode='after')
    def positivos(self):
        self.punto = self.punto.strip()
        if any(v <= 0 or v >= 1000 or v.as_tuple().exponent < -2 for v in self.valores.values()):
            raise ValueError('cada medida va en centímetros, mayor que cero y con dos decimales como máximo')
        return self


class Especificacion(Estricto):
    oc_numero: str | None = Field(default=None, min_length=1, max_length=40)
    oc_fecha: date | None = None
    costura: str | None = Field(default=None, max_length=2000)
    empaque: str | None = Field(default=None, max_length=2000)
    medidas: list[Medida] = Field(default=[], max_length=60)

    @model_validator(mode='after')
    def puntos_unicos(self):
        if len({m.punto.upper() for m in self.medidas}) < len(self.medidas):
            raise ValueError('cada punto de medida va una sola vez')
        return self


EDITABLE = ('registrada', 'recibida', 'en_proceso', 'en_auditoria', 'observada')
TIPOS = {b'%PDF': 'application/pdf', b'\xff\xd8\xff': 'image/jpeg', b'\x89PNG': 'image/png'}


def _orden_editable(conn, orden_id: str) -> dict:
    o = _no_existe(repo.orden(conn, orden_id), 'orden de servicio')
    if o['estado'] not in EDITABLE:
        raise ErrorNegocio(409, 'ESTADO', f"la orden {o['registro']} está {o['estado']}: su especificación ya no cambia")
    return o


@router.get('/ordenes/{orden_id}/especificacion')
def ver_especificacion(orden_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        o = _no_existe(repo.orden(conn, orden_id), 'orden de servicio')
        e = repo.especificacion(conn, orden_id) or {'oc_numero': None, 'oc_fecha': None, 'costura': None, 'empaque': None, 'medidas': []}
        return {**e, 'tallas': repo.tallas_orden(conn, orden_id), 'archivos': repo.archivos(conn, orden_id)}


@router.put('/ordenes/{orden_id}/especificacion')
def guardar_especificacion(d: Especificacion, orden_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    """Número y fecha de la OC del cliente, puntos de medida por talla con su tolerancia e indicaciones de costura y empaque."""
    with transaccion(token) as conn:
        repo.exigir_permiso_orden(conn)
        o = _orden_editable(conn, orden_id)
        tallas = {x['talla'] for x in o['lineas']}
        for m in d.medidas:
            fuera = sorted(set(m.valores) - tallas)
            if fuera:
                raise ErrorNegocio(422, 'DATOS', f"la talla {fuera[0]} no está en la orden {o['registro']}")
        if d.oc_fecha and d.oc_fecha > date.fromisoformat(o['fecha_recepcion']):
            raise ErrorNegocio(422, 'DATOS', 'la fecha de la OC no puede ser posterior a la recepción de la orden')
        repo.guardar_especificacion(conn, orden_id, {**d.model_dump(exclude={'medidas'}), 'oc_fecha': d.oc_fecha.isoformat() if d.oc_fecha else None,
                                                     'medidas': [m.model_dump() for m in d.medidas]})
        return {**repo.especificacion(conn, orden_id), 'tallas': repo.tallas_orden(conn, orden_id), 'archivos': repo.archivos(conn, orden_id)}


@router.get('/ordenes/{orden_id}/especificacion/pdf')
def hoja_especificacion(orden_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    """Hoja de especificaciones para la línea de costura: OC, medidas por talla con tolerancia e indicaciones."""
    with transaccion(token) as conn:
        o = _no_existe(repo.orden(conn, orden_id), 'orden de servicio')
        e = repo.especificacion(conn, orden_id)
        if e is None:
            raise ErrorNegocio(409, 'SIN_ESPECIFICACION', f"la orden {o['registro']} no tiene hoja de especificaciones")
        contenido = tickets.hoja_especificacion(repo.empresa_actual(conn), {**o, 'tallas': repo.tallas_orden(conn, orden_id)}, e)
    return Response(content=contenido, media_type='application/pdf', headers={'Content-Disposition': f'inline; filename="especificacion-{o["registro"]}.pdf"'})


@router.post('/ordenes/{orden_id}/archivos', status_code=201)
async def subir_archivo(orden_id: str = Path(pattern=UUID_RE), archivo: UploadFile = File(), token: str = Depends(token_actual)):
    """Archivo del cliente (OC, ficha técnica o foto): PDF, JPEG o PNG de hasta 5 MB; el tipo se lee del contenido, no del nombre."""
    contenido = await archivo.read(5 * 1024 * 1024 + 1)
    if not contenido or len(contenido) > 5 * 1024 * 1024:
        raise ErrorNegocio(422, 'DATOS', 'el archivo va de 1 byte a 5 MB')
    mime = next((m for firma, m in TIPOS.items() if contenido.startswith(firma)), None)
    if mime is None:
        raise ErrorNegocio(422, 'DATOS', 'solo se aceptan archivos PDF, JPEG o PNG')
    nombre = ''.join(c for c in (archivo.filename or 'archivo').split('/')[-1].split('\\')[-1] if c.isprintable() and c not in '<>:"|?*')[:120] or 'archivo'
    huella = hashlib.sha256(contenido).hexdigest()
    with transaccion(token) as conn:
        repo.exigir_permiso_orden(conn)
        _orden_editable(conn, orden_id)
        previo = repo.archivo_existe(conn, orden_id, huella)
        if previo:
            raise ErrorNegocio(409, 'DUPLICADO', f'ese archivo ya está en la orden como {previo}')
        repo.guardar_archivo(conn, orden_id, nombre, mime, contenido, huella)
        return repo.archivos(conn, orden_id)


@router.get('/ordenes/{orden_id}/archivos/{archivo_id}')
def descargar_archivo(orden_id: str = Path(pattern=UUID_RE), archivo_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        a = _no_existe(repo.archivo(conn, orden_id, archivo_id), 'archivo')
    return Response(content=bytes(a['contenido']), media_type=a['mime'],
                    headers={'Content-Disposition': f"attachment; filename*=UTF-8''{quote(a['nombre'])}", 'X-Content-Type-Options': 'nosniff'})


@router.delete('/ordenes/{orden_id}/archivos/{archivo_id}', status_code=204)
def borrar_archivo(orden_id: str = Path(pattern=UUID_RE), archivo_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        repo.exigir_permiso_orden(conn)
        _orden_editable(conn, orden_id)
        if repo.borrar_archivo(conn, orden_id, archivo_id) == 0:
            raise ErrorNegocio(404, 'NO_EXISTE', 'archivo inexistente')
    return Response(status_code=204)


# ---- D-147: requerimientos de producción que Comercial envía por evento; se convierten en orden (y en servicio de taller si van a tercero) ----
class OrdenDeRequerimiento(Estricto):
    modelo_id: str = Field(pattern=UUID_RE)
    precio: Decimal = Field(gt=0, max_digits=12, decimal_places=4)
    fecha_recepcion: date
    sistema: SISTEMA = 'linea'


@router.get('/requerimientos')
def listar_requerimientos(estado: Literal['pendiente', 'atendido'] | None = None, token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        return repo.requerimientos(conn, estado)


@router.post('/requerimientos/{requerimiento_id}/orden', status_code=201)
def atender_requerimiento(d: OrdenDeRequerimiento, requerimiento_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    """Abre la orden del estilo pedido con su matriz de colores y tallas; si va a tercero, con el servicio del taller al precio pactado."""
    with transaccion(token) as conn:
        repo.exigir_permiso_orden(conn)
        r = _no_existe(repo.requerimiento(conn, requerimiento_id), 'requerimiento')
        if r['estado'] != 'pendiente':
            raise ErrorNegocio(409, 'ESTADO', f"el requerimiento ya está atendido con la orden {r['orden']}")
        if d.fecha_recepcion > date.fromisoformat(r['entrega']):
            raise ErrorNegocio(422, 'DATOS', f"la orden no puede empezar después de la entrega comprometida ({r['entrega']})")
        orden = _nueva_orden(conn, OrdenNueva(cliente_id=r['cliente_id'], modelo_id=d.modelo_id, referencia=f"{r['po']} · {r['pedido']}"[:60], precio=d.precio,
                                             fecha_recepcion=d.fecha_recepcion, fecha_entrega=date.fromisoformat(r['entrega']), sistema=d.sistema,
                                             lineas=[LineaOrden(**x) for x in r['lineas']]))
        if r['destino'] == 'tercero':
            repo.crear_subcontrato(conn, orden, r['tercero_id'], r['servicio'], r['precio_servicio'])
        repo.atender(conn, requerimiento_id, orden)
        eventos.publicar(conn, 'confeccion.pedido', orden, {'pedido': {'pedido_id': r['pedido_id'], 'estilo': r['estilo'], 'orden': repo.registro_orden(conn, orden)}},
                         d.fecha_recepcion.isoformat(), solo=('comercial',))
        return {**repo.requerimiento(conn, requerimiento_id), 'detalle_orden': _detalle(conn, orden)}
