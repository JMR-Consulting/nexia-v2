"""Cobranza de cuotas (D-260): segunda microapp. La junta del mercado o la empresa de taxis registra a sus asociados (puestos o choferes) por
grupo (pabellón o paradero), define sus cuotas mensuales o diarias, las genera para el mes o el día y cobra con un toque; el cobro cancela
las cuotas de la más antigua a la más nueva. El cobro publica cobranza_cuotas.cobro solo a Contabilidad (caja o banco contra 759101,
configurable, D-213). Lo cobrado no se borra: se anula con motivo, se revierte el asiento y la deuda vuelve. La hoja de control (D-266) muestra
la semana o el mes de las cuotas diarias por asociado y día, con su resumen para WhatsApp."""
from calendar import monthrange
from datetime import date, timedelta
from decimal import Decimal
from typing import Literal

from fastapi import APIRouter, Depends, Path, Query
from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.cobranza_cuotas import repositorio as repo
from app.comun.errores import ErrorNegocio
from app.comun.sesion import token_actual
from app.db import transaccion
from app.plataforma import eventos

router = APIRouter(prefix='/api/cobranza-cuotas', tags=['cobranza_cuotas'])
UUID_RE = r'^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$'
FECHA_RE = r'^[0-9]{4}-[0-9]{2}-[0-9]{2}$'
COBRAR, ANULAR, MAESTRO = 'cobranza_cuotas.cobro.registrar', 'cobranza_cuotas.cobro.anular', 'cobranza_cuotas.maestro.administrar'
MEDIO = {'efectivo': 'Efectivo', 'yape': 'Yape', 'plin': 'Plin'}


def _abrir(conn, permiso: str | None = None, fecha: str | None = None) -> None:
    if not eventos.habilitado(conn, 'cobranza_cuotas', fecha or date.today().isoformat()):
        raise ErrorNegocio(403, 'MODULO', 'la empresa no tiene contratada la microapp Cobranza de cuotas')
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


# ---- configuración ----
class Config(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)
    nombre: str = Field(min_length=2, max_length=80)
    asociado: Literal['puesto', 'chofer', 'socio']
    grupo: Literal['pabellon', 'paradero', 'sector']


@router.get('/configuracion')
def ver_config(token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        _abrir(conn)
        return repo.config(conn) or {'nombre': None, 'asociado': None, 'grupo': None}


@router.put('/configuracion')
def guardar_config(d: Config, token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        _abrir(conn, MAESTRO)
        repo.guardar_config(conn, d.model_dump())
        return repo.config(conn)


# ---- grupos ----
class Grupo(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)
    nombre: str = Field(min_length=1, max_length=60)


@router.get('/grupos')
def listar_grupos(token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        _abrir(conn)
        return repo.grupos(conn)


@router.post('/grupos', status_code=201)
def crear_grupo(d: Grupo, token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        _abrir(conn, MAESTRO)
        if repo.grupo_por_nombre(conn, d.nombre):
            raise ErrorNegocio(409, 'DUPLICADO', f'ya existe el grupo {d.nombre}')
        return repo.grupo(conn, repo.crear_grupo(conn, d.nombre))


# ---- asociados ----
class Asociado(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)
    codigo: str = Field(min_length=1, max_length=20)
    nombre: str = Field(min_length=2, max_length=80)
    grupo_id: str | None = Field(default=None, pattern=UUID_RE)
    telefono: str | None = Field(default=None, pattern=r'^[1-9][0-9]{7,14}$')


class CambioAsociado(Asociado):
    activo: bool


def _validar_asociado(conn, d: Asociado, propio: str | None) -> None:
    if d.grupo_id:
        g = _existe(repo.grupo(conn, d.grupo_id), 'grupo')
        if not g['activo']:
            raise ErrorNegocio(409, 'ESTADO', f"el grupo {g['nombre']} está desactivado")
    otro = repo.asociado_por_codigo(conn, d.codigo)
    if otro and otro['id'] != propio:
        raise ErrorNegocio(409, 'DUPLICADO', f'ya existe el asociado {d.codigo}')


@router.get('/asociados')
def listar_asociados(token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        _abrir(conn)
        return repo.asociados(conn)


@router.post('/asociados', status_code=201)
def crear_asociado(d: Asociado, token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        _abrir(conn, MAESTRO)
        _validar_asociado(conn, d, None)
        return repo.asociado(conn, repo.crear_asociado(conn, d.model_dump()))


@router.put('/asociados/{asociado_id}')
def cambiar_asociado(d: CambioAsociado, asociado_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        _abrir(conn, MAESTRO)
        _existe(repo.asociado(conn, asociado_id), 'asociado')
        _validar_asociado(conn, d, asociado_id)
        repo.cambiar_asociado(conn, asociado_id, d.model_dump())
        return repo.asociado(conn, asociado_id)


# ---- cuotas ----
class Cuota(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)
    nombre: str = Field(min_length=2, max_length=60)
    importe: Decimal = Field(gt=0, max_digits=12, decimal_places=2)
    periodicidad: Literal['mensual', 'diaria']
    dias: list[int] | None = Field(default=None, min_length=1, max_length=7)   # días de cobro de la cuota diaria (1 lunes … 7 domingo)

    @model_validator(mode='after')
    def _dias(self):
        if self.periodicidad == 'diaria':
            if not self.dias:
                raise ValueError('la cuota diaria indica sus días de cobro')
            if any(x < 1 or x > 7 for x in self.dias) or len(set(self.dias)) != len(self.dias):
                raise ValueError('los días de cobro van del 1 (lunes) al 7 (domingo), sin repetir')
            self.dias = sorted(self.dias)
        elif self.dias is not None:
            raise ValueError('la cuota mensual no lleva días de cobro')
        return self


class CambioCuota(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)
    nombre: str = Field(min_length=2, max_length=60)
    importe: Decimal = Field(gt=0, max_digits=12, decimal_places=2)
    activo: bool


@router.get('/cuotas')
def listar_cuotas(token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        _abrir(conn)
        return repo.cuotas(conn)


@router.post('/cuotas', status_code=201)
def crear_cuota(d: Cuota, token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        _abrir(conn, MAESTRO)
        if repo.cuota_por_nombre(conn, d.nombre):
            raise ErrorNegocio(409, 'DUPLICADO', f'ya existe la cuota {d.nombre}')
        return repo.cuota(conn, repo.crear_cuota(conn, d.model_dump()))


@router.put('/cuotas/{cuota_id}')
def cambiar_cuota(d: CambioCuota, cuota_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    """El nuevo importe rige para lo que se genere después; lo ya cargado conserva su importe."""
    with transaccion(token) as conn:
        _abrir(conn, MAESTRO)
        _existe(repo.cuota(conn, cuota_id), 'cuota')
        otra = repo.cuota_por_nombre(conn, d.nombre)
        if otra and otra['id'] != cuota_id:
            raise ErrorNegocio(409, 'DUPLICADO', f'ya existe la cuota {d.nombre}')
        repo.cambiar_cuota(conn, cuota_id, d.model_dump())
        return repo.cuota(conn, cuota_id)


# ---- generación y estado ----
class Generacion(BaseModel):
    model_config = ConfigDict(extra='forbid')
    fecha: str = Field(pattern=FECHA_RE)


@router.post('/cargos/generacion')
def generar(d: Generacion, token: str = Depends(token_actual)):
    fecha = _fecha(d.fecha)
    with transaccion(token) as conn:
        _abrir(conn, COBRAR, fecha)
        return {'fecha': fecha, **repo.generar(conn, fecha)}


@router.get('/estado')
def ver_estado(grupo_id: str | None = Query(default=None, pattern=UUID_RE), token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        _abrir(conn)
        filas = repo.estado(conn, grupo_id)
        return {'deuda_total': sum((x['deuda'] for x in filas), Decimal('0.00')), 'al_dia': sum(1 for x in filas if x['deuda'] == 0),
                'deben': sum(1 for x in filas if x['deuda'] > 0), 'asociados': filas}


# ---- hoja de control ----
MESES = ('enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio', 'julio', 'agosto', 'setiembre', 'octubre', 'noviembre', 'diciembre')
INICIAL = 'LMMJVSD'


def rango(periodo: str, f: date) -> tuple[list[date], str]:
    """Los días de la semana (lunes a domingo) o del mes que contiene la fecha, con su nombre para el título."""
    if periodo == 'semana':
        lunes = f - timedelta(days=f.weekday())
        return [lunes + timedelta(days=i) for i in range(7)], f'semana del {lunes.day} de {MESES[lunes.month - 1]}'
    n = monthrange(f.year, f.month)[1]
    return [date(f.year, f.month, i) for i in range(1, n + 1)], f'{MESES[f.month - 1]} de {f.year}'


def soles(x: Decimal) -> str:
    return f'S/ {x:,.2f}'


def hoja(asociados: list[dict], cargos: list[dict], dias_cobro: list[int], dias: list[date], hoy: date, titulo: str) -> dict:
    """Grilla por asociado y día: pagó (importe), a medias (lo pagado), no pagó, libre (no es día de cobro) o vacío (sin cargar o por venir).
    No pagó y libre solo hasta hoy, y libre desde la primera cuota diaria del asociado: antes no tenía cuota."""
    por = {(c['asociado_id'], c['fecha']): c for c in cargos}
    totales = [Decimal('0.00')] * len(dias)
    filas, lineas = [], []
    for n, a in enumerate(asociados, 1):
        celdas, total, cuenta = [], Decimal('0.00'), {'pagado': 0, 'parcial': 0, 'debe': 0, 'libre': 0}
        for j, d in enumerate(dias):
            c = por.get((a['id'], d))
            if c and c['pagado'] >= c['importe']:
                estado, importe = 'pagado', c['pagado']
            elif c and c['pagado'] > 0:
                estado, importe = 'parcial', c['pagado']
            elif c:
                estado, importe = ('debe' if d <= hoy else ''), None
            else:
                estado, importe = ('libre' if dias_cobro and d.isoweekday() not in dias_cobro and a['primera'] and a['primera'] <= d <= hoy else ''), None
            if estado:
                cuenta[estado] += 1
            if importe is not None:
                total += importe
                totales[j] += importe
            celdas.append({'estado': estado, 'importe': importe})
        filas.append({'n': n, 'asociado_id': a['id'], 'codigo': a['codigo'], 'nombre': a['nombre'], 'celdas': celdas, 'total': total,
                      'pagos': cuenta['pagado'], 'a_medias': cuenta['parcial'], 'sin_pagar': cuenta['debe'], 'libres': cuenta['libre']})
        extra = ''.join(f' · {v} {t}' for v, t in ((cuenta['parcial'], 'a medias'), (cuenta['libre'], 'libre' if cuenta['libre'] == 1 else 'libres'),
                                                     (cuenta['debe'], 'sin pagar')) if v)
        lineas.append(f"{n}. {a['nombre']}: {soles(total)} · {cuenta['pagado']} {'pago' if cuenta['pagado'] == 1 else 'pagos'}{extra}")
    gran = sum(totales, Decimal('0.00'))
    texto = '\n'.join([f'*{titulo}*', *lineas, f'*Total: {soles(gran)}*'])
    return {'dias': [{'fecha': d.isoformat(), 'rotulo': f'{INICIAL[d.weekday()]}{d.day}'} for d in dias], 'filas': filas,
            'totales_dia': totales, 'total': gran, 'texto': texto}


@router.get('/hoja')
def ver_hoja(periodo: Literal['semana', 'mes'] = Query(), fecha: str = Query(pattern=FECHA_RE),
             grupo_id: str | None = Query(default=None, pattern=UUID_RE), token: str = Depends(token_actual)):
    """Hoja de control de las cuotas diarias de la semana o del mes, por grupo o de todos, con el texto para enviar por WhatsApp."""
    f = date.fromisoformat(_fecha(fecha))
    with transaccion(token) as conn:
        _abrir(conn)
        cfg = repo.config(conn)
        if cfg is None:
            raise ErrorNegocio(409, 'CONFIGURACION', 'configure primero la organización')
        g = _existe(repo.grupo(conn, grupo_id), 'grupo') if grupo_id else None
        dias, nombre = rango(periodo, f)
        desde, hasta = dias[0].isoformat(), dias[-1].isoformat()
        titulo = f"{cfg['nombre']} · {g['nombre'] if g else 'Todos'} · {nombre}"
        r = hoja(repo.asociados_hoja(conn, grupo_id, desde, hasta), repo.cargos_diarios(conn, desde, hasta), repo.dias_de_cobro(conn), dias,
                 date.today(), titulo)
        return {'periodo': periodo, 'desde': desde, 'hasta': hasta, 'grupo': g['nombre'] if g else None, 'titulo': titulo, **r}


# ---- cobros ----
class Cobro(BaseModel):
    model_config = ConfigDict(extra='forbid')
    asociado_id: str = Field(pattern=UUID_RE)
    fecha: str = Field(pattern=FECHA_RE)
    medio: Literal['efectivo', 'yape', 'plin']
    importe: Decimal = Field(gt=0, max_digits=12, decimal_places=2)


def _aplicar(pendientes: list[dict], importe: Decimal) -> list[tuple[str, Decimal]]:
    """Reparte el importe del cobro de la cuota más antigua a la más nueva."""
    r, resto = [], importe
    for p in pendientes:
        if resto <= 0:
            break
        x = min(resto, p['saldo'])
        r.append((p['id'], x))
        resto -= x
    return r


def _datos(c: dict) -> dict:
    importe = format(c['importe'], 'f')
    return {'efectivo' if c['medio'] == 'efectivo' else 'billetera': importe, 'cuota': importe,
            'glosa': f"Cobro de cuotas {c['registro']} · {c['codigo']} {c['nombre']} · {MEDIO[c['medio']]}"[:200]}


@router.get('/cobros')
def listar_cobros(fecha: str = Query(pattern=FECHA_RE), token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        _abrir(conn)
        return repo.cobros(conn, fecha)


@router.post('/cobros', status_code=201)
def cobrar(d: Cobro, token: str = Depends(token_actual)):
    fecha = _fecha(d.fecha)
    with transaccion(token) as conn:
        _abrir(conn, COBRAR, fecha)
        a = _existe(repo.asociado(conn, d.asociado_id), 'asociado')
        pend = repo.pendientes(conn, d.asociado_id)
        deuda = sum((p['saldo'] for p in pend), Decimal('0.00'))
        if deuda == 0:
            raise ErrorNegocio(409, 'ESTADO', f"{a['codigo']} {a['nombre']} no tiene cuotas pendientes")
        if d.importe > deuda:
            raise ErrorNegocio(422, 'DATOS', f"el importe supera la deuda de {a['codigo']} {a['nombre']} (S/ {deuda})")
        doc = repo.registrar_cobro(conn, {'asociado_id': d.asociado_id, 'fecha': fecha, 'medio': d.medio, 'importe': d.importe}, _aplicar(pend, d.importe))
        if doc is None:
            raise ErrorNegocio(409, 'CONFIGURACION', 'la empresa no tiene el tipo de documento CBC (cobro de cuotas) configurado')
        c = repo.cobro(conn, doc)
        _, r = eventos.publicar(conn, 'cobranza_cuotas.cobro', doc, _datos(c), fecha, solo=('contabilidad',))
        if 'contabilidad' in r and r['contabilidad']['asiento_id'] is None:
            raise ErrorNegocio(409, 'SIN_ASIENTO', 'el cobro no genera asiento con la plantilla vigente')
        return repo.cobro(conn, doc)


class Anulacion(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)
    motivo: str = Field(min_length=5, max_length=200)


@router.post('/cobros/{cobro_id}/anulacion')
def anular(d: Anulacion, cobro_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        _abrir(conn, ANULAR)
        c = _existe(repo.cobro(conn, cobro_id), 'cobro')
        if c['anulado']:
            raise ErrorNegocio(409, 'ESTADO', f"el cobro {c['registro']} ya está anulado")
        if c['asiento_id']:
            datos = {**_datos(c), 'glosa': f"Anulación de {c['registro']} · {d.motivo}"[:200]}
            _, r = eventos.publicar(conn, 'cobranza_cuotas.cobro_anulado', cobro_id, datos, c['fecha'], solo=('contabilidad',))
            if 'contabilidad' in r and r['contabilidad']['asiento_id'] is None:
                raise ErrorNegocio(409, 'SIN_ASIENTO', 'la anulación no genera asiento con la plantilla vigente')
        repo.anular_cobro(conn, cobro_id, d.motivo)
        return repo.cobro(conn, cobro_id)


# ---- revisión diaria del chofer y del auto (D-263) ----
class Revision(BaseModel):
    """En orden (true) u observado (false); lo que no se revisó va en null. Al menos uno de los dos."""
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)
    chofer: bool | None = None
    auto: bool | None = None
    observacion: str | None = Field(default=None, min_length=3, max_length=200)

    @model_validator(mode='after')
    def _algo(self):
        if self.chofer is None and self.auto is None:
            raise ValueError('marque la revisión del chofer, la del auto o ambas')
        return self


@router.get('/revisiones')
def listar_revisiones(fecha: str = Query(pattern=FECHA_RE), grupo_id: str | None = Query(default=None, pattern=UUID_RE),
                      token: str = Depends(token_actual)):
    """La revisión del día por asociado activo, con cuántos están en orden, observados y sin revisar."""
    with transaccion(token) as conn:
        _abrir(conn)
        lista = repo.revisiones(conn, _fecha(fecha), grupo_id)
    observados = sum(x['chofer'] is False or x['auto'] is False for x in lista)
    sin_revisar = sum(x['chofer'] is None and x['auto'] is None for x in lista)
    return {'fecha': fecha, 'en_orden': len(lista) - observados - sin_revisar, 'observados': observados, 'sin_revisar': sin_revisar, 'asociados': lista}


@router.put('/revisiones/{asociado_id}/{fecha}')
def revisar(d: Revision, asociado_id: str = Path(pattern=UUID_RE), fecha: str = Path(pattern=FECHA_RE), token: str = Depends(token_actual)):
    """Marca la revisión del día; volver a marcar la corrige."""
    with transaccion(token) as conn:
        f = _fecha(fecha)
        _abrir(conn, COBRAR, f)
        a = _existe(repo.asociado(conn, asociado_id), 'asociado')
        if not a['activo']:
            raise ErrorNegocio(409, 'ESTADO', f"el asociado {a['codigo']} está desactivado")
        repo.guardar_revision(conn, asociado_id, f, d.model_dump())
        return repo.revision(conn, asociado_id, f)

