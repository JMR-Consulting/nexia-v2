"""NEXIA Activo fijo AF.1 (D-205): clases de activo, registro de bienes con su carga inicial, lecturas de uso, depreciación mensual
contable y tributaria con su asiento, y cuadro de depreciación.

La depreciación del periodo es un documento DAF: calcula cada bien según su método, guarda la tributaria y la diferencia temporal, y publica
el evento activo_fijo.depreciacion con el gasto por cuenta y centro de costo (y su destino) contra la depreciación acumulada. Se procesa un
periodo tras otro; solo el último puede anularse, con su asiento revertido, para volver a calcularlo."""
import calendar
from datetime import date
from decimal import Decimal
from typing import Literal

from fastapi import APIRouter, Depends, Path, Query
from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.activo_fijo import calculo
from app.activo_fijo import repositorio as repo
from app.comun.errores import ErrorNegocio
from app.comun.sesion import token_actual
from app.db import transaccion
from app.plataforma import eventos

router = APIRouter(prefix='/api/activo-fijo', tags=['activo_fijo'])
UUID_RE = r'^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$'
PERIODO_RE = r'^[0-9]{4}-(0[1-9]|1[0-2])$'
CUENTA = Field(pattern=r'^[0-9]{6}$')
Metodo = Literal['linea_recta', 'unidades', 'saldo_decreciente', 'suma_digitos']
ADMINISTRAR, DEPRECIAR = 'activo_fijo.activo.administrar', 'activo_fijo.depreciacion.registrar'


def _abrir(conn, fecha: str, permiso: str | None) -> None:
    if not eventos.habilitado(conn, 'activo_fijo', fecha):
        raise ErrorNegocio(403, 'MODULO', 'la empresa no tiene contratado el módulo Activo fijo')
    if permiso:
        repo.exigir_permiso(conn, permiso)


def _existe(x, que: str):
    if x is None:
        raise ErrorNegocio(404, 'NO_EXISTE', f'{que} inexistente')
    return x


# ---- clases de activo ----
class Clase(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)
    nombre: str = Field(min_length=2, max_length=80)
    cuenta_activo: str = CUENTA
    deprecia: bool = True
    cuenta_acumulada: str | None = Field(default=None, pattern=r'^[0-9]{6}$')
    cuenta_gasto: str | None = Field(default=None, pattern=r'^[0-9]{6}$')
    metodo: Metodo | None = None
    vida_util_meses: int | None = Field(default=None, ge=1, le=1200)
    unidad: Literal['km', 'hora', 'tonelada', 'unidad', 'semana'] | None = None
    tasa_tributaria: Decimal | None = Field(default=None, gt=0, le=100, max_digits=5, decimal_places=2)

    @model_validator(mode='after')
    def _coherente(self):
        datos = (self.cuenta_acumulada, self.cuenta_gasto, self.metodo, self.vida_util_meses, self.tasa_tributaria)
        if self.deprecia and None in datos:
            raise ValueError('la clase que se deprecia lleva cuenta de depreciación acumulada, cuenta de gasto, método, vida útil y tasa tributaria')
        if not self.deprecia and any(x is not None for x in datos + (self.unidad,)):
            raise ValueError('la clase que no se deprecia (terrenos) no lleva cuentas de depreciación, método, vida útil, unidad ni tasa')
        if (self.metodo == 'unidades') != (self.unidad is not None):
            raise ValueError('el método de unidades de producción lleva su unidad (km, hora, tonelada, unidad o semana) y los demás no')
        if self.metodo == 'suma_digitos' and self.vida_util_meses % 12:
            raise ValueError('la suma de dígitos va por años: la vida útil debe ser de años completos (múltiplo de 12 meses)')
        if self.deprecia and (not self.cuenta_acumulada.startswith('39') or not self.cuenta_gasto.startswith('68')):
            raise ValueError('la depreciación acumulada va en la 39 y el gasto en la 68')
        if not self.cuenta_activo.startswith(('33', '34')):
            raise ValueError('el activo va en la 33 (propiedades, planta y equipo) o en la 34 (intangibles, D-254)')
        return self


class ClaseNueva(Clase):
    codigo: str = Field(pattern=r'^[A-Z0-9-]{2,10}$')


class ClaseCambio(Clase):
    activa: bool = True


@router.get('/clases')
def listar_clases(token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        _abrir(conn, date.today().isoformat(), None)
        return repo.clases(conn)


@router.post('/clases', status_code=201)
def crear_clase(d: ClaseNueva, token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        _abrir(conn, date.today().isoformat(), ADMINISTRAR)
        if repo.clase_por_codigo(conn, d.codigo):
            raise ErrorNegocio(409, 'DUPLICADO', f'ya existe la clase {d.codigo}')
        return repo.clase(conn, repo.crear_clase(conn, d.model_dump()))


@router.put('/clases/{clase_id}')
def cambiar_clase(d: ClaseCambio, clase_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    """Los nuevos valores por defecto rigen para los bienes que se registren después; si la clase ya tiene bienes no cambia si se deprecia."""
    with transaccion(token) as conn:
        _abrir(conn, date.today().isoformat(), ADMINISTRAR)
        k = _existe(repo.clase(conn, clase_id), 'clase de activo')
        if d.deprecia != k['deprecia'] and repo.bienes_de_clase(conn, clase_id):
            raise ErrorNegocio(409, 'ESTADO', f"la clase {k['codigo']} ya tiene bienes: no cambia si se deprecia o no")
        repo.actualizar_clase(conn, clase_id, d.model_dump())
        return repo.clase(conn, clase_id)


# ---- bienes ----
class Activo(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)
    codigo: str = Field(pattern=r'^[A-Z0-9-]{1,20}$')
    descripcion: str = Field(min_length=2, max_length=200)
    clase: str = Field(pattern=r'^[A-Z0-9-]{2,10}$')
    marca: str | None = Field(default=None, min_length=1, max_length=60)
    modelo: str | None = Field(default=None, min_length=1, max_length=60)
    serie: str | None = Field(default=None, min_length=1, max_length=60)
    placa: str | None = Field(default=None, pattern=r'^[A-Z0-9-]{3,10}$')
    ubicacion: str | None = Field(default=None, min_length=2, max_length=80)
    centro_costo: str = Field(pattern=r'^[A-Z0-9-]{1,20}$')
    comprobante: str | None = Field(default=None, min_length=3, max_length=40)
    adquisicion: date
    inicio: date | None = None                              # por defecto, la fecha de adquisición
    costo: Decimal = Field(gt=0, max_digits=18, decimal_places=2)
    residual: Decimal = Field(default=Decimal('0'), ge=0, max_digits=18, decimal_places=2)
    metodo: Metodo | None = None                            # por defecto, los de su clase
    vida_util_meses: int | None = Field(default=None, ge=1, le=1200)
    unidades_vida: Decimal | None = Field(default=None, gt=0, max_digits=14, decimal_places=2)
    tasa_tributaria: Decimal | None = Field(default=None, gt=0, le=100, max_digits=5, decimal_places=2)
    leasing: bool = False
    # carga inicial: lo depreciado antes de NEX.IA hasta el periodo de corte
    corte: str | None = Field(default=None, pattern=PERIODO_RE)
    acumulada_inicial: Decimal = Field(default=Decimal('0'), ge=0, max_digits=18, decimal_places=2)
    tributaria_inicial: Decimal = Field(default=Decimal('0'), ge=0, max_digits=18, decimal_places=2)
    unidades_iniciales: Decimal = Field(default=Decimal('0'), ge=0, max_digits=14, decimal_places=2)

    @model_validator(mode='after')
    def _coherente(self):
        if self.inicio and self.inicio < self.adquisicion:
            raise ValueError('el inicio de uso no puede ser anterior a la adquisición')
        if self.residual >= self.costo:
            raise ValueError('el valor residual debe ser menor que el costo')
        if (self.acumulada_inicial or self.tributaria_inicial or self.unidades_iniciales) and not self.corte:
            raise ValueError('la depreciación acumulada inicial va con su periodo de corte')
        if self.acumulada_inicial > self.costo - self.residual or self.tributaria_inicial > self.costo:
            raise ValueError('la depreciación acumulada inicial no puede superar lo depreciable')
        return self


def _datos_activo(conn, d: Activo) -> dict:
    """Completa con los valores de la clase y valida contra ella."""
    k = repo.clase_por_codigo(conn, d.clase)
    if k is None or not k['activa']:
        raise ErrorNegocio(422, 'DATOS', f'la clase de activo {d.clase} no existe o no está activa')
    c = repo.centro_costo(conn, d.centro_costo)
    if c is None:
        raise ErrorNegocio(422, 'DATOS', f'el centro de costo {d.centro_costo} no existe')
    x = d.model_dump()
    x |= {'clase_id': k['id'], 'centro_costo_id': c['id'], 'inicio': (d.inicio or d.adquisicion).isoformat(), 'adquisicion': d.adquisicion.isoformat()}
    if not k['deprecia']:
        if d.metodo or d.vida_util_meses or d.unidades_vida or d.tasa_tributaria or d.acumulada_inicial or d.tributaria_inicial or d.residual:
            raise ErrorNegocio(422, 'DATOS', f"la clase {k['codigo']} no se deprecia: el bien no lleva método, vida útil, tasa, residual ni depreciación")
        return x | {'metodo': None, 'vida_util_meses': None, 'tasa_tributaria': None, 'unidades_vida': None}
    x['metodo'] = d.metodo or k['metodo']
    x['vida_util_meses'] = d.vida_util_meses or k['vida_util_meses']
    x['tasa_tributaria'] = d.tasa_tributaria or k['tasa_tributaria']
    if (x['metodo'] == 'unidades') != (d.unidades_vida is not None):
        raise ErrorNegocio(422, 'DATOS', 'el método de unidades de producción lleva las unidades de toda la vida útil (km, horas o toneladas) y los demás no')
    if x['metodo'] == 'unidades' and k['unidad'] is None:
        raise ErrorNegocio(422, 'DATOS', f"la clase {k['codigo']} no tiene unidad de uso: elija otro método o defina la unidad en la clase")
    if x['metodo'] == 'suma_digitos' and x['vida_util_meses'] % 12:
        raise ErrorNegocio(422, 'DATOS', 'la suma de dígitos va por años: la vida útil debe ser de años completos (múltiplo de 12 meses)')
    if d.leasing and not d.vida_util_meses:
        raise ErrorNegocio(422, 'DATOS', 'el bien en arrendamiento financiero se deprecia en el plazo del contrato: indique la vida útil en meses')
    return x


def _ficha(conn, activo_id: str) -> dict:
    a = _existe(repo.activo(conn, activo_id), 'activo')
    h = repo.historial(conn, activo_id)
    acumulada = h[-1]['acumulada'] if h else a['acumulada_inicial']
    tributaria = h[-1]['tributaria_acumulada'] if h else a['tributaria_inicial']
    return {**a, 'acumulada': acumulada, 'valor_neto': a['costo'] - acumulada, 'tributaria_acumulada': tributaria, 'diferencia': acumulada - tributaria,
            'lecturas': repo.lecturas(conn, activo_id), 'historial': h, 'movimientos': repo.movimientos(conn, activo_id)}


@router.get('/activos')
def listar_activos(clase: str | None = Query(default=None, pattern=r'^[A-Z0-9-]{2,10}$'), estado: Literal['activo', 'baja', 'vendido'] | None = None,
                   token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        _abrir(conn, date.today().isoformat(), None)
        k = None
        if clase:
            k = _existe(repo.clase_por_codigo(conn, clase), 'clase de activo')['id']
        return repo.activos(conn, k, estado)


@router.post('/activos', status_code=201)
def crear_activo(d: Activo, token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        _abrir(conn, date.today().isoformat(), ADMINISTRAR)
        x = _datos_activo(conn, d)
        repetido = repo.activo_repetido(conn, d.codigo, d.placa)
        if repetido:
            raise ErrorNegocio(409, 'DUPLICADO', f'ya existe un activo con el {repetido}')
        ultimo = repo.ultimo_periodo(conn)
        if ultimo and d.corte and d.corte < ultimo:
            raise ErrorNegocio(422, 'DATOS', f'el corte {d.corte} es anterior a la última depreciación registrada ({ultimo})')
        return _ficha(conn, repo.crear_activo(conn, x))


@router.get('/activos/{activo_id}')
def ver_activo(activo_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        _abrir(conn, date.today().isoformat(), None)
        return _ficha(conn, activo_id)


DEPRECIATIVOS = ('clase', 'costo', 'residual', 'adquisicion', 'inicio', 'metodo', 'vida_util_meses', 'unidades_vida', 'tasa_tributaria', 'leasing', 'corte',
                 'acumulada_inicial', 'tributaria_inicial', 'unidades_iniciales')


def _igual(a, b) -> bool:
    if a is None or b is None or isinstance(a, bool) or isinstance(b, bool):
        return a == b
    try:
        return Decimal(str(a)) == Decimal(str(b))
    except ArithmeticError:
        return str(a) == str(b)


@router.put('/activos/{activo_id}')
def cambiar_activo(d: Activo, activo_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    """Los datos descriptivos se corrigen siempre; los que mueven la depreciación (clase, costo, residual, fechas, método, vida útil, tasa,
    corte y acumuladas) solo mientras el bien no tenga periodos depreciados en NEX.IA."""
    with transaccion(token) as conn:
        _abrir(conn, date.today().isoformat(), ADMINISTRAR)
        a = _existe(repo.activo(conn, activo_id), 'activo')
        x = _datos_activo(conn, d)
        repetido = repo.activo_repetido(conn, d.codigo, d.placa, activo_id)
        if repetido:
            raise ErrorNegocio(409, 'DUPLICADO', f'ya existe un activo con el {repetido}')
        if repo.periodos_depreciados(conn, activo_id):
            for k in DEPRECIATIVOS:
                if not _igual(a[k], d.clase if k == 'clase' else x[k]):
                    raise ErrorNegocio(409, 'ESTADO', f"el activo {a['codigo']} ya tiene depreciación registrada: no cambia {k.replace('_', ' ')}")
        repo.actualizar_activo(conn, activo_id, x)
        return _ficha(conn, activo_id)


class Lectura(BaseModel):
    model_config = ConfigDict(extra='forbid')
    unidades: Decimal = Field(ge=0, max_digits=14, decimal_places=2)


@router.put('/activos/{activo_id}/lecturas/{periodo}')
def fijar_lectura(d: Lectura, activo_id: str = Path(pattern=UUID_RE), periodo: str = Path(pattern=PERIODO_RE), token: str = Depends(token_actual)):
    """Uso del bien en el periodo (km recorridos, horas, toneladas) para el método de unidades de producción."""
    with transaccion(token) as conn:
        _abrir(conn, f'{periodo}-01', DEPRECIAR)
        a = _existe(repo.activo(conn, activo_id), 'activo')
        if a['metodo'] != 'unidades':
            raise ErrorNegocio(422, 'DATOS', f"el activo {a['codigo']} no se deprecia por unidades de producción")
        ultimo = repo.ultimo_periodo(conn)
        if ultimo and periodo <= ultimo:
            raise ErrorNegocio(409, 'ESTADO', f'el periodo {periodo} ya está depreciado: anule su depreciación para corregir la lectura')
        repo.fijar_lectura(conn, activo_id, periodo, d.unidades)
        return _ficha(conn, activo_id)


# ---- depreciación del periodo ----
class Periodo(BaseModel):
    model_config = ConfigDict(extra='forbid')
    periodo: str = Field(pattern=PERIODO_RE)


def _calcular(conn, periodo: str) -> tuple[list[dict], list[str]]:
    """Lo de cada bien en el periodo y los bienes por unidades sin lectura."""
    lineas, sin_lectura = [], []
    for a in repo.por_depreciar(conn, periodo):
        m = calculo.mes_de_vida(a['inicio'], periodo)
        if a['metodo'] == 'unidades' and a['unidades'] is None:
            sin_lectura.append(a['codigo'])
            continue
        c = calculo.contable(a['metodo'], a['costo'], a['residual'], a['vida_util_meses'], m, a['acumulada'], a['unidades'], a['unidades_vida'])
        t = calculo.tributaria(a['costo'], a['tasa_tributaria'], m, a['tributaria_acumulada'])
        if c or t:
            lineas.append({**a, 'contable': c, 'tributaria': t, 'acumulada': a['acumulada'] + c, 'tributaria_acumulada': a['tributaria_acumulada'] + t,
                           'unidades': a['unidades'] if a['metodo'] == 'unidades' else None})
    return lineas, sin_lectura


def _vista(conn, doc: str) -> dict:
    p = _existe(repo.depreciacion(conn, doc), 'depreciación')
    lineas = repo.lineas_depreciacion(conn, doc)
    return {**p, 'diferencia': p['contable'] - p['tributaria'], 'lineas': lineas}


def _datos_evento(conn, doc: str, periodo: str) -> dict:
    s = lambda v: format(v, 'f')
    lineas = []
    for g in repo.datos_asiento(conn, doc):
        lineas.append({'cuenta': g['cuenta_gasto'], 'cc': g['centro_costo'], 'gasto': s(g['importe']),
                       **({'base_destino': s(g['importe'])} if g['cuenta_destino'] else {})})
        lineas.append({'cuenta': g['cuenta_acumulada'], 'acumulada': s(g['importe'])})
    return {'lineas': lineas, 'glosa': f'Depreciación del activo fijo {periodo}'}


@router.post('/depreciaciones', status_code=201)
def depreciar(d: Periodo, token: str = Depends(token_actual)):
    anio, mes = map(int, d.periodo.split('-'))
    fecha = date(anio, mes, calendar.monthrange(anio, mes)[1]).isoformat()
    with transaccion(token) as conn:
        _abrir(conn, fecha, DEPRECIAR)
        ultimo = repo.ultimo_periodo(conn)
        if ultimo and calculo.mes(d.periodo) != calculo.mes(ultimo) + 1:
            siguiente = calculo.periodo_de(calculo.mes(ultimo) + 1)
            raise ErrorNegocio(409, 'ESTADO', f'el último periodo depreciado es {ultimo}: corresponde {siguiente}' if d.periodo > ultimo
                               else f'el periodo {d.periodo} ya está depreciado')
        lineas, sin_lectura = _calcular(conn, d.periodo)
        if sin_lectura:
            raise ErrorNegocio(422, 'DATOS', f"falta la lectura de uso del {d.periodo} de: {', '.join(sin_lectura)}")
        if not lineas:
            raise ErrorNegocio(422, 'DATOS', f'no hay bienes que depreciar en el {d.periodo}')
        doc = repo.registrar_depreciacion(conn, d.periodo, fecha, lineas, sum(x['contable'] for x in lineas), sum(x['tributaria'] for x in lineas))
        _, r = eventos.publicar(conn, 'activo_fijo.depreciacion', doc, _datos_evento(conn, doc, d.periodo), fecha)
        if 'contabilidad' in r and r['contabilidad']['asiento_id'] is None and any(x['contable'] for x in lineas):
            raise ErrorNegocio(409, 'SIN_ASIENTO', 'la depreciación no genera asiento con la plantilla vigente')
        return _vista(conn, doc)


@router.get('/depreciaciones')
def listar_depreciaciones(token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        _abrir(conn, date.today().isoformat(), None)
        return repo.depreciaciones(conn)


@router.get('/depreciaciones/{doc}')
def ver_depreciacion(doc: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        _abrir(conn, date.today().isoformat(), None)
        return _vista(conn, doc)


class Anulacion(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)
    motivo: str = Field(min_length=5, max_length=200)


@router.post('/depreciaciones/{doc}/anulacion')
def anular(d: Anulacion, doc: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    """Solo la última depreciación: su asiento se revierte con otro del mismo periodo y el periodo queda para volver a calcularse."""
    with transaccion(token) as conn:
        p = _existe(repo.depreciacion(conn, doc), 'depreciación')
        anio, mes = map(int, p['periodo'].split('-'))
        fecha = date(anio, mes, calendar.monthrange(anio, mes)[1]).isoformat()
        _abrir(conn, fecha, DEPRECIAR)
        if p['anulada']:
            raise ErrorNegocio(409, 'ESTADO', f"la depreciación {p['registro']} ya está anulada")
        if p['periodo'] != repo.ultimo_periodo(conn):
            raise ErrorNegocio(409, 'ESTADO', f"solo se anula la última depreciación; la del {p['periodo']} tiene periodos posteriores")
        datos = _datos_evento(conn, doc, p['periodo'])
        datos['glosa'] = f"Reversión de la depreciación del activo fijo {p['periodo']}: {d.motivo}"[:200]
        _, r = eventos.publicar(conn, 'activo_fijo.depreciacion_anulada', doc, datos, fecha)
        if 'contabilidad' in r and r['contabilidad']['asiento_id'] is None and p['contable']:
            raise ErrorNegocio(409, 'SIN_ASIENTO', 'la reversión no genera asiento con la plantilla vigente')
        repo.anular_depreciacion(conn, doc, d.motivo)
        return _vista(conn, doc)


@router.get('/cuadro')
def cuadro(periodo: str = Query(pattern=PERIODO_RE), token: str = Depends(token_actual)):
    """Cuadro de depreciación al cierre del periodo, por bien y con totales por clase: costo, depreciación del ejercicio y acumulada,
    contable y tributaria, valor neto y diferencia temporal."""
    with transaccion(token) as conn:
        _abrir(conn, f'{periodo}-01', None)
        bienes = [{**b, 'valor_neto': b['costo'] - b['acumulada'], 'diferencia': b['acumulada'] - b['tributaria_acumulada']} for b in repo.cuadro(conn, periodo)]
        totales: dict[str, dict] = {}
        campos = ('costo', 'contable_ejercicio', 'acumulada', 'valor_neto', 'tributaria_ejercicio', 'tributaria_acumulada', 'diferencia')
        for b in bienes:
            t = totales.setdefault(b['clase'], {'clase': b['clase'], 'bienes': 0, **{c: Decimal('0.00') for c in campos}})
            t['bienes'] += 1
            for c in campos:
                t[c] += b[c]
        total = {'bienes': len(bienes), **{c: sum((t[c] for t in totales.values()), Decimal('0.00')) for c in campos}}
        return {'periodo': periodo, 'bienes': bienes, 'clases': list(totales.values()), 'total': total}
