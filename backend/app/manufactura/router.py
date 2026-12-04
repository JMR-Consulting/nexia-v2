"""NEXIA Manufactura, núcleo por OP para todos los sectores (D-149, D-161).

La OP lleva el producto, la cantidad, las fechas y, si lo hay, el pedido del cliente. Su ruta de etapas sale de la configuración de la
empresa (prendas: corte, costura, acabado, calidad; alimentos: recepción, selección, proceso, envasado) y cada etapa va en planta o con un
tercero con RUC. La receta dice qué materiales requiere y el avance por etapa registra lo que entra, lo que sale bueno hacia la etapa
siguiente, la merma y la segunda. La OP es objeto de costo: Almacenes le carga los materiales y Compras los servicios de terceros."""
from datetime import date
from decimal import Decimal
from typing import Literal

from fastapi import APIRouter, Depends, Path, Query
from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.comun.errores import ErrorNegocio
from app.comun.sesion import token_actual
from app.db import transaccion
from app.manufactura import repositorio as repo
from app.plataforma import eventos

router = APIRouter(prefix='/api/manufactura', tags=['manufactura'])
UUID_RE = r'^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$'
RUC = r'^(10|15|17|20)[0-9]{9}$'
ETAPA = r'^[A-Za-z0-9_]{2,15}$'
CANTIDAD = dict(ge=0, max_digits=14, decimal_places=3)


class Estricto(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)


class Etapa(Estricto):
    codigo: str = Field(pattern=ETAPA)
    nombre: str = Field(min_length=2, max_length=40)

    @model_validator(mode='after')
    def mayusculas(self):
        self.codigo = self.codigo.upper()
        return self


class Etapas(Estricto):
    etapas: list[Etapa] = Field(max_length=50)

    @model_validator(mode='after')
    def sin_repetir(self):
        if len({e.codigo for e in self.etapas}) < len(self.etapas):
            raise ValueError('cada etapa va una sola vez')
        return self


class PasoRuta(Estricto):
    etapa: str = Field(pattern=ETAPA)
    destino: Literal['planta', 'tercero'] = 'planta'
    ruc_taller: str | None = Field(default=None, pattern=RUC)

    @model_validator(mode='after')
    def taller(self):
        self.etapa = self.etapa.upper()
        if (self.destino == 'tercero') != (self.ruc_taller is not None):
            raise ValueError('la etapa con tercero lleva el RUC del taller; en planta, sin él')
        return self


class Material(Estricto):
    item_id: str = Field(pattern=UUID_RE)
    cantidad: Decimal = Field(gt=0, max_digits=14, decimal_places=4)


class NuevaOP(Estricto):
    fecha: date
    entrega: date
    item_id: str = Field(pattern=UUID_RE)
    cantidad: Decimal = Field(gt=0, max_digits=14, decimal_places=3)
    pedido: str | None = Field(default=None, min_length=1, max_length=40)
    ruta: list[PasoRuta] | None = Field(default=None, min_length=1, max_length=20)   # sin ruta: las etapas de la empresa, en planta
    materiales: list[Material] = Field(default_factory=list, max_length=100)

    @model_validator(mode='after')
    def coherente(self):
        if self.entrega < self.fecha:
            raise ValueError('la entrega no puede ser anterior a la OP')
        if self.ruta and len({p.etapa for p in self.ruta}) < len(self.ruta):
            raise ValueError('cada etapa va una sola vez en la ruta')
        if len({m.item_id for m in self.materiales}) < len(self.materiales):
            raise ValueError('cada material va una sola vez en la receta')
        return self


class Avance(Estricto):
    fecha: date
    etapa: str = Field(pattern=ETAPA)
    entra: Decimal = Field(default=Decimal('0'), **CANTIDAD)
    sale: Decimal = Field(default=Decimal('0'), **CANTIDAD)
    merma: Decimal = Field(default=Decimal('0'), **CANTIDAD)
    segunda: Decimal = Field(default=Decimal('0'), **CANTIDAD)
    guia: str | None = Field(default=None, pattern=r'^[A-Za-z0-9]{1,4}-[0-9]{1,8}$')
    observacion: str | None = Field(default=None, min_length=2, max_length=200)

    @model_validator(mode='after')
    def algo(self):
        self.etapa = self.etapa.upper()
        self.guia = self.guia.upper() if self.guia else None
        if self.entra + self.sale + self.merma + self.segunda <= 0:
            raise ValueError('el avance registra algo que entra, sale, se merma o queda de segunda')
        return self


class Anulacion(Estricto):
    motivo: str = Field(min_length=3, max_length=300)


SUBMODULOS = {'corte': 'Corte', 'acabado': 'Acabado', 'calidad': 'Calidad'}


def _abrir(conn, fecha: str, permiso: bool = True, submodulo: str | None = None) -> None:
    """Manufactura contratada y, si se indica, su submódulo (D-168): Corte, Acabado y Calidad se contratan y se desmontan por separado."""
    if not eventos.habilitado(conn, 'manufactura', fecha):
        raise ErrorNegocio(403, 'MODULO', 'la empresa no tiene contratado el módulo Manufactura')
    if submodulo and not eventos.habilitado(conn, submodulo, fecha):
        raise ErrorNegocio(403, 'MODULO', f'la empresa no tiene contratado el módulo Manufactura · {SUBMODULOS[submodulo]}')
    if permiso:
        repo.exigir_permiso(conn)


def _op(conn, op_id: str) -> dict:
    x = repo.op(conn, op_id)
    if x is None:
        raise ErrorNegocio(404, 'NO_EXISTE', 'OP inexistente')
    return x


@router.get('/etapas')
def ver_etapas(token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        _abrir(conn, date.today().isoformat(), permiso=False)
        return repo.etapas(conn)


@router.put('/etapas')
def cambiar_etapas(d: Etapas, token: str = Depends(token_actual)):
    """Las etapas de la empresa en su orden habitual; es la ruta que toma una OP que no trae la suya. Una etapa usada en alguna OP no se quita."""
    with transaccion(token) as conn:
        _abrir(conn, date.today().isoformat())
        usadas = repo.etapas_en_uso(conn, [e.codigo for e in d.etapas])
        if usadas:
            raise ErrorNegocio(409, 'EN_USO', f"no se puede quitar {', '.join(usadas)}: ya está en la ruta de alguna OP")
        repo.reemplazar_etapas(conn, [e.model_dump() for e in d.etapas])
        return repo.etapas(conn)


@router.post('/ops', status_code=201)
def crear_op(d: NuevaOP, token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        _abrir(conn, d.fecha.isoformat())
        return repo.op(conn, crear(conn, d))


def crear(conn, d: NuevaOP) -> str:
    """Crea la OP con su ruta y su receta; la usan la OP directa y la OP desde el pedido de Comercial (D-167)."""
    ids = [d.item_id] + [m.item_id for m in d.materiales]
    it = repo.items(conn, ids)
    if faltan := [i for i in ids if i not in it]:
        raise ErrorNegocio(404, 'NO_EXISTE', f"ítem inexistente: {', '.join(faltan)}")
    producto = it[d.item_id]
    if producto['tipo'] == 'servicio':
        raise ErrorNegocio(422, 'DATOS', f"el ítem {producto['codigo']} es un servicio: una OP fabrica un producto")
    if d.item_id in [m.item_id for m in d.materiales]:
        raise ErrorNegocio(422, 'DATOS', f"el producto {producto['codigo']} no puede ser material de su propia OP")
    catalogo = {e['codigo']: e for e in repo.etapas(conn)}
    pasos = d.ruta or [PasoRuta(etapa=c) for c in catalogo]
    if not pasos:
        raise ErrorNegocio(422, 'DATOS', 'la empresa no tiene etapas de producción: regístrelas o envíe la ruta de la OP')
    if faltan := [p.etapa for p in pasos if p.etapa not in catalogo]:
        raise ErrorNegocio(422, 'DATOS', f"etapa inexistente: {', '.join(faltan)}")
    ruta = []
    for p in pasos:
        t = None
        if p.ruc_taller:
            t = repo.tercero(conn, p.ruc_taller)
            if t is None:
                raise ErrorNegocio(422, 'DATOS', f'el taller con RUC {p.ruc_taller} no está registrado en Terceros')
        ruta.append({'etapa': p.etapa, 'destino': p.destino, 'tercero_id': t['id'] if t else None})
    return repo.crear_op(conn, {'fecha': d.fecha.isoformat(), 'entrega': d.entrega.isoformat(), 'item_id': d.item_id, 'cantidad': d.cantidad,
                                'pedido': d.pedido, 'producto': f"{producto['codigo']} {producto['descripcion']}"}, ruta,
                         [m.model_dump() for m in d.materiales])


@router.get('/ops')
def listar_ops(estado: Literal['abierta', 'en_proceso', 'terminada', 'liquidada', 'anulada'] | None = Query(default=None), token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        _abrir(conn, date.today().isoformat(), permiso=False)
        return repo.ops(conn, estado)


@router.get('/ops/{op_id}')
def ver_op(op_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        _abrir(conn, date.today().isoformat(), permiso=False)
        return _op(conn, op_id)


@router.post('/ops/{op_id}/avances', status_code=201)
def avanzar(d: Avance, op_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    """Parte de avance de una etapa. A la primera etapa entra hasta la cantidad de la OP; a cada etapa siguiente, hasta lo que salió bueno de la
    anterior. De una etapa no sale (bueno, merma o segunda) más de lo que entró."""
    with transaccion(token) as conn:
        _abrir(conn, d.fecha.isoformat())
        registrar_avance(conn, op_id, d)
        return repo.op(conn, op_id)


def registrar_avance(conn, op_id: str, d: Avance) -> str:
    """Valida y registra el parte de avance; lo usan el parte directo y el envío y la devolución de paquetes al taller (D-182)."""
    x = _op(conn, op_id)
    if x['estado'] not in ('abierta', 'en_proceso'):
        raise ErrorNegocio(409, 'ESTADO', f"la OP {x['registro']} está {x['estado'].replace('_', ' ')}")
    if d.fecha < date.fromisoformat(x['fecha']):
        raise ErrorNegocio(422, 'DATOS', 'el avance no puede ser anterior a la OP')
    pos = next((i for i, r in enumerate(x['ruta']) if r['etapa'] == d.etapa), None)
    if pos is None:
        raise ErrorNegocio(422, 'DATOS', f"la etapa {d.etapa} no está en la ruta de la OP {x['registro']}")
    r = x['ruta'][pos]
    tope = x['cantidad'] if pos == 0 else x['ruta'][pos - 1]['sale']
    origen = 'la cantidad de la OP' if pos == 0 else f"lo que salió bueno de {x['ruta'][pos - 1]['nombre']}"
    if r['entra'] + d.entra > tope:
        raise ErrorNegocio(422, 'DATOS', f"a {r['nombre']} pueden entrar {tope - r['entra']} más ({origen}) y el parte trae {d.entra}")
    salen = d.sale + d.merma + d.segunda
    if r['sale'] + r['merma'] + r['segunda'] + salen > r['entra'] + d.entra:
        raise ErrorNegocio(422, 'DATOS', f"en {r['nombre']} hay {r['en_proceso'] + d.entra} en proceso y el parte saca {salen}")
    return repo.avanzar(conn, op_id, {'fecha': d.fecha.isoformat(), 'etapa': d.etapa, 'entra': d.entra, 'sale': d.sale, 'merma': d.merma,
                                      'segunda': d.segunda, 'guia': d.guia, 'observacion': d.observacion})


@router.post('/ops/{op_id}/anulacion')
def anular(d: Anulacion, op_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    """Se anula la OP que aún no tiene avance."""
    with transaccion(token) as conn:
        _abrir(conn, date.today().isoformat())
        x = _op(conn, op_id)
        if x['estado'] != 'abierta':
            raise ErrorNegocio(409, 'ESTADO', f"la OP {x['registro']} ya tiene avance o está {x['estado'].replace('_', ' ')}: no se anula")
        repo.anular(conn, op_id, d.motivo)
        return repo.op(conn, op_id)
