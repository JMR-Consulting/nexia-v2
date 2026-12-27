"""Mi Puesto (D-264): tercera microapp. El puesto de mercado cierra el día con lo vendido en efectivo, lo vendido por Yape o Plin y lo
comprado o gastado; según el rubro anota la merma en kilos (pollería, carnes), la merma en soles (verduras, frutas, especería) o los platos
vendidos (menú y juguería) y ve su indicador: merma, costo real del kilo o costo por plato. El cierre con venta publica mi_puesto.cierre y
Contabilidad, si está contratada, arma el asiento con la plantilla vigente (D-213). Corregir el cierre anula el anterior con su asiento
espejo (mi_puesto.cierre_anulado) y registra el nuevo. Lleva además el fiado de sus clientes, lo que debe a sus proveedores (control propio,
sin asiento) y la lista de productos que se acaban."""
from datetime import date
from decimal import Decimal
from typing import Literal

from fastapi import APIRouter, Depends, Path, Query
from pydantic import BaseModel, ConfigDict, Field

from app.comun.errores import ErrorNegocio
from app.comun.sesion import token_actual
from app.db import transaccion
from app.mi_puesto import repositorio as repo
from app.plataforma import eventos

router = APIRouter(prefix='/api/mi-puesto', tags=['mi_puesto'])
UUID_RE = r'^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$'
FECHA_RE = r'^[0-9]{4}-[0-9]{2}-[0-9]{2}$'
REGISTRAR, ANULAR, MAESTRO = 'mi_puesto.cierre.registrar', 'mi_puesto.cierre.anular', 'mi_puesto.maestro.administrar'
RUBRO = {'polleria': 'Pollería', 'carnes': 'Carnes', 'verduras': 'Verduras', 'frutas': 'Frutas', 'abarrotes': 'Abarrotes', 'especeria': 'Especería',
         'menu': 'Menú y juguería', 'bazar': 'Bazar'}
KILOS = ('kg_comprados', 'precio_kg', 'kg_merma', 'subproductos')
CAMPOS = {'polleria': KILOS, 'carnes': KILOS, 'verduras': ('merma_soles',), 'frutas': ('merma_soles',), 'especeria': ('merma_soles',),
          'menu': ('platos',), 'abarrotes': (), 'bazar': ()}
NOMBRE_CAMPO = {'kg_comprados': 'kilos comprados', 'precio_kg': 'precio por kilo', 'kg_merma': 'kilos de merma', 'subproductos': 'venta de menudencia o recortes',
                'merma_soles': 'merma en soles', 'platos': 'platos vendidos'}
Q = Decimal('0.01')


def _abrir(conn, permiso: str | None = None, fecha: str | None = None) -> None:
    if not eventos.habilitado(conn, 'mi_puesto', fecha or date.today().isoformat()):
        raise ErrorNegocio(403, 'MODULO', 'la empresa no tiene contratada la microapp Mi Puesto')
    if permiso:
        repo.exigir_permiso(conn, permiso)


def _existe(x, que: str):
    if x is None:
        raise ErrorNegocio(404, 'NO_EXISTE', f'{que} inexistente')
    return x


def _fecha(f: str) -> str:
    try:
        d = date.fromisoformat(f)
    except ValueError:
        raise ErrorNegocio(422, 'DATOS', f'fecha inválida: {f}') from None
    if d > date.today():
        raise ErrorNegocio(422, 'DATOS', 'la fecha no puede ser posterior a hoy')
    return d.isoformat()


def _config(conn) -> dict:
    cfg = repo.config(conn)
    if cfg is None:
        raise ErrorNegocio(409, 'CONFIGURACION', 'configure primero el nombre y el rubro del puesto')
    return cfg


# ---- configuración ----
class Config(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)
    nombre: str = Field(min_length=2, max_length=80)
    rubro: Literal['polleria', 'carnes', 'verduras', 'frutas', 'abarrotes', 'especeria', 'menu', 'bazar']


@router.get('/configuracion')
def ver_config(token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        _abrir(conn)
        return repo.config(conn) or {'nombre': None, 'rubro': None}


@router.put('/configuracion')
def guardar_config(d: Config, token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        _abrir(conn, MAESTRO)
        repo.guardar_config(conn, d.nombre, d.rubro)
        return repo.config(conn)


# ---- cierre del día ----
def _importe():
    return Field(ge=0, max_digits=12, decimal_places=2)


class Cierre(BaseModel):
    model_config = ConfigDict(extra='forbid')
    efectivo: Decimal = _importe()
    billetera: Decimal = _importe()
    compras: Decimal = _importe()
    kg_comprados: Decimal | None = Field(default=None, gt=0, max_digits=10, decimal_places=2)
    precio_kg: Decimal | None = Field(default=None, gt=0, max_digits=10, decimal_places=2)
    kg_merma: Decimal | None = Field(default=None, ge=0, max_digits=10, decimal_places=2)
    subproductos: Decimal | None = Field(default=None, ge=0, max_digits=12, decimal_places=2)
    merma_soles: Decimal | None = Field(default=None, ge=0, max_digits=12, decimal_places=2)
    platos: int | None = Field(default=None, gt=0, le=100000)


def _validar_rubro(d: Cierre, rubro: str) -> None:
    for campo in ('kg_comprados', 'precio_kg', 'kg_merma', 'subproductos', 'merma_soles', 'platos'):
        if getattr(d, campo) is not None and campo not in CAMPOS[rubro]:
            raise ErrorNegocio(422, 'DATOS', f'el rubro {RUBRO[rubro]} no anota {NOMBRE_CAMPO[campo]}')
    if rubro in ('polleria', 'carnes') and d.kg_comprados is None and any(getattr(d, c) is not None for c in KILOS[1:]):
        raise ErrorNegocio(422, 'DATOS', 'indique los kilos comprados')
    if d.kg_merma is not None and d.kg_comprados is not None and d.kg_merma >= d.kg_comprados:
        raise ErrorNegocio(422, 'DATOS', 'la merma debe ser menor que los kilos comprados')


def _datos(c: dict, rubro: str) -> dict:
    """Hechos del asiento: lo que entró a caja (efectivo) y al banco (Yape o Plin) y la venta de mercadería o de lo elaborado (menú)."""
    datos = {k: format(c[k], 'f') for k in ('efectivo', 'billetera') if c[k]}
    datos['elaborado' if rubro == 'menu' else 'mercaderia'] = format(c['ventas'], 'f')
    datos['glosa'] = f"Mi Puesto {c['registro']} · cierre del {c['fecha']}"
    return datos


def _anular(conn, c: dict, motivo: str, rubro: str) -> None:
    if c['asiento_id']:
        datos = {**_datos(c, rubro), 'glosa': f"Anulación de {c['registro']} · {motivo}"[:200]}
        _, r = eventos.publicar(conn, 'mi_puesto.cierre_anulado', c['id'], datos, c['fecha'], solo=('contabilidad',))
        if 'contabilidad' in r and r['contabilidad']['asiento_id'] is None:
            raise ErrorNegocio(409, 'SIN_ASIENTO', 'la anulación no genera asiento con la plantilla vigente')
    repo.anular_cierre(conn, c['id'], motivo)


CAMBIA = ('efectivo', 'billetera', 'compras', 'kg_comprados', 'precio_kg', 'kg_merma', 'subproductos', 'merma_soles', 'platos')


@router.put('/cierres/{fecha}')
def cerrar(d: Cierre, fecha: str = Path(pattern=FECHA_RE), token: str = Depends(token_actual)):
    """Cierra el día; si ya estaba cerrado con otros números, anula el cierre anterior (con su asiento espejo) y registra el nuevo."""
    f = _fecha(fecha)
    with transaccion(token) as conn:
        _abrir(conn, REGISTRAR, f)
        cfg = _config(conn)
        _validar_rubro(d, cfg['rubro'])
        nuevo = d.model_dump()
        previo = repo.cierre_vigente(conn, f)
        if previo:
            if all(previo[k] == nuevo[k] for k in CAMBIA):
                return previo
            repo.exigir_permiso(conn, ANULAR)
            _anular(conn, previo, 'Corrección del cierre del día', cfg['rubro'])
        doc = repo.registrar_cierre(conn, {'fecha': f, **nuevo})
        if doc is None:
            raise ErrorNegocio(409, 'CONFIGURACION', 'la empresa no tiene el tipo de documento MPT (Mi Puesto) configurado')
        c = repo.cierre(conn, doc)
        if c['ventas']:
            _, r = eventos.publicar(conn, 'mi_puesto.cierre', doc, _datos(c, cfg['rubro']), f, solo=('contabilidad',))
            if 'contabilidad' in r and r['contabilidad']['asiento_id'] is None:
                raise ErrorNegocio(409, 'SIN_ASIENTO', 'el cierre no genera asiento con la plantilla vigente')
        return repo.cierre(conn, doc)


class Anulacion(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)
    motivo: str = Field(min_length=5, max_length=200)


@router.post('/cierres/{cierre_id}/anulacion')
def anular_cierre(d: Anulacion, cierre_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        _abrir(conn, ANULAR)
        c = _existe(repo.cierre(conn, cierre_id), 'cierre')
        if c['anulado']:
            raise ErrorNegocio(409, 'ESTADO', f"el cierre {c['registro']} ya está anulado")
        _anular(conn, c, d.motivo, _config(conn)['rubro'])
        return repo.cierre(conn, cierre_id)


def _div(a: Decimal, b: Decimal) -> str | None:
    return str((a / b).quantize(Q)) if b else None


def indicador(rubro: str | None, dias: list[dict]) -> dict | None:
    """Lo que el rubro mira: merma en kilos y costo real del kilo, merma en soles o costo y ganancia por plato."""
    compras = sum((x['compras'] for x in dias), Decimal(0))
    if rubro in ('polleria', 'carnes'):
        con = [x for x in dias if x['kg_comprados'] is not None]
        kg = sum((x['kg_comprados'] for x in con), Decimal(0))
        merma = sum((x['kg_merma'] or 0 for x in con), Decimal(0))
        costo = sum((x['kg_comprados'] * x['precio_kg'] for x in con if x['precio_kg'] is not None), Decimal(0))
        sub = sum((x['subproductos'] or 0 for x in con), Decimal(0))
        con_precio = all(x['precio_kg'] is not None for x in con)
        return {'tipo': 'kilos', 'kg_comprados': str(kg.quantize(Q)), 'kg_merma': str(merma.quantize(Q)), 'merma_pct': _div(merma * 100, kg),
                'subproductos': str(sub.quantize(Q)), 'costo_kg_real': _div(costo - sub, kg - merma) if con and con_precio else None}
    if rubro in ('verduras', 'frutas', 'especeria'):
        merma = sum((x['merma_soles'] or 0 for x in dias), Decimal(0))
        return {'tipo': 'merma', 'merma_soles': str(merma.quantize(Q)), 'merma_pct': _div(merma * 100, compras)}
    if rubro == 'menu':
        con = [x for x in dias if x['platos']]
        platos = sum(x['platos'] for x in con)
        c = sum((x['compras'] for x in con), Decimal(0))
        v = sum((x['ventas'] for x in con), Decimal(0))
        return {'tipo': 'platos', 'platos': platos, 'costo_plato': _div(c, Decimal(platos)), 'precio_plato': _div(v, Decimal(platos)),
                'ganancia_plato': _div(v - c, Decimal(platos))}
    return None


@router.get('/cierres')
def listar_cierres(desde: str = Query(pattern=FECHA_RE), hasta: str = Query(pattern=FECHA_RE), token: str = Depends(token_actual)):
    """Cierres vigentes del periodo (hasta un año), sus totales y el indicador del rubro."""
    try:
        d, h = date.fromisoformat(desde), date.fromisoformat(hasta)
    except ValueError:
        raise ErrorNegocio(422, 'DATOS', 'fecha inválida') from None
    if d > h or (h - d).days > 366:
        raise ErrorNegocio(422, 'DATOS', 'el periodo va de una fecha a otra posterior, hasta un año')
    with transaccion(token) as conn:
        _abrir(conn)
        cfg = repo.config(conn)
        dias = repo.cierres(conn, desde, hasta)
    t = {k: sum((x[k] for x in dias), Decimal(0)).quantize(Q) for k in ('efectivo', 'billetera', 'ventas', 'compras', 'ganancia')}
    return {'desde': desde, 'hasta': hasta, 'rubro': cfg['rubro'] if cfg else None, 'dias': dias, 'totales': t, 'indicador': indicador(cfg['rubro'] if cfg else None, dias)}


# ---- clientes con fiado y proveedores ----
class Persona(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)
    nombre: str = Field(min_length=2, max_length=60)
    telefono: str | None = Field(default=None, pattern=r'^[1-9][0-9]{7,14}$')


class NuevaPersona(Persona):
    tipo: Literal['cliente', 'proveedor']


class CambioPersona(Persona):
    activo: bool


@router.get('/personas')
def listar_personas(tipo: Literal['cliente', 'proveedor'] | None = None, token: str = Depends(token_actual)):
    """Clientes con su fiado y proveedores con lo que se les debe (saldo)."""
    with transaccion(token) as conn:
        _abrir(conn)
        return repo.personas(conn, tipo)


@router.post('/personas', status_code=201)
def crear_persona(d: NuevaPersona, token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        _abrir(conn, REGISTRAR)
        if repo.persona_por_nombre(conn, d.tipo, d.nombre):
            raise ErrorNegocio(409, 'DUPLICADO', f'ya existe el {d.tipo} {d.nombre}')
        return repo.persona(conn, repo.crear_persona(conn, d.tipo, d.nombre, d.telefono))


@router.put('/personas/{persona_id}')
def cambiar_persona(d: CambioPersona, persona_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        _abrir(conn, REGISTRAR)
        p = _existe(repo.persona(conn, persona_id), 'cliente o proveedor')
        otro = repo.persona_por_nombre(conn, p['tipo'], d.nombre)
        if otro and otro['id'] != persona_id:
            raise ErrorNegocio(409, 'DUPLICADO', f"ya existe el {p['tipo']} {d.nombre}")
        repo.cambiar_persona(conn, persona_id, d.nombre, d.telefono, d.activo)
        return repo.persona(conn, persona_id)


# ---- fiado y pagos ----
class Deuda(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)
    persona_id: str = Field(pattern=UUID_RE)
    fecha: str = Field(pattern=FECHA_RE)
    tipo: Literal['deuda', 'pago']
    importe: Decimal = Field(gt=0, max_digits=12, decimal_places=2)
    nota: str | None = Field(default=None, min_length=1, max_length=120)


@router.get('/deudas')
def listar_deudas(persona_id: str | None = Query(default=None, pattern=UUID_RE), token: str = Depends(token_actual)):
    """Fiado, compras fiadas y pagos, del más reciente al más antiguo (hasta 500)."""
    with transaccion(token) as conn:
        _abrir(conn)
        return repo.deudas(conn, persona_id)


@router.post('/deudas', status_code=201)
def registrar_deuda(d: Deuda, token: str = Depends(token_actual)):
    """Cliente: fió (deuda) o pagó (pago). Proveedor: compré fiado (deuda) o le pagué (pago). No se paga más de lo que se debe."""
    f = _fecha(d.fecha)
    with transaccion(token) as conn:
        _abrir(conn, REGISTRAR, f)
        p = _existe(repo.persona(conn, d.persona_id), 'cliente o proveedor')
        if not p['activo']:
            raise ErrorNegocio(409, 'ESTADO', f"{p['nombre']} está desactivado")
        if d.tipo == 'pago' and d.importe > p['saldo']:
            raise ErrorNegocio(409, 'SALDO', f"el pago supera lo que se debe: S/ {p['saldo']}")
        return repo.deuda(conn, repo.registrar_deuda(conn, {**d.model_dump(), 'fecha': f}))


@router.post('/deudas/{deuda_id}/anulacion')
def anular_deuda(d: Anulacion, deuda_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        _abrir(conn, ANULAR)
        x = _existe(repo.deuda(conn, deuda_id), 'movimiento')
        if x['anulado']:
            raise ErrorNegocio(409, 'ESTADO', 'el movimiento ya está anulado')
        if x['tipo'] == 'deuda' and repo.persona(conn, x['persona_id'])['saldo'] < x['importe']:
            raise ErrorNegocio(409, 'SALDO', 'ya se pagó parte de esa deuda: anule primero el pago')
        repo.anular_deuda(conn, deuda_id, d.motivo)
        return repo.deuda(conn, deuda_id)


# ---- productos que se acaban ----
class Producto(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)
    nombre: str = Field(min_length=2, max_length=60)


class CambioProducto(Producto):
    estado: Literal['hay', 'poco', 'acabo']
    activo: bool


@router.get('/productos')
def listar_productos(token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        _abrir(conn)
        return repo.productos(conn)


@router.post('/productos', status_code=201)
def crear_producto(d: Producto, token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        _abrir(conn, REGISTRAR)
        if repo.producto_por_nombre(conn, d.nombre):
            raise ErrorNegocio(409, 'DUPLICADO', f'ya existe el producto {d.nombre}')
        return repo.producto(conn, repo.crear_producto(conn, d.nombre))


@router.put('/productos/{producto_id}')
def cambiar_producto(d: CambioProducto, producto_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    """Hay, queda poco o se acabó; el estado cambia con cada toque en la pantalla."""
    with transaccion(token) as conn:
        _abrir(conn, REGISTRAR)
        _existe(repo.producto(conn, producto_id), 'producto')
        otro = repo.producto_por_nombre(conn, d.nombre)
        if otro and otro['id'] != producto_id:
            raise ErrorNegocio(409, 'DUPLICADO', f'ya existe el producto {d.nombre}')
        repo.cambiar_producto(conn, producto_id, d.nombre, d.estado, d.activo)
        return repo.producto(conn, producto_id)
