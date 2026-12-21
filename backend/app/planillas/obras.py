"""Construcción civil (D-133): obras de más de 50 UIT, tabla del convenio por categoría y vigencia, tareo semanal por obra y
planilla semanal (documento PCC) con su asiento, si hay Contabilidad, y el neto por pagar de cada obrero en Tesorería."""
from datetime import date, timedelta
from decimal import Decimal
from typing import Literal

from fastapi import APIRouter, Depends, Path, Query, Response
from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.comun.errores import ErrorNegocio
from app.comun.sesion import lectura, token_actual
from app.db import transaccion
from app.planillas import boletas, construccion
from app.planillas import repositorio as repo
from app.plataforma import eventos

router = APIRouter(prefix='/api/planillas/construccion', dependencies=[Depends(lectura('planillas.planilla.consultar'))], tags=['planillas'])
UUID_RE = r'^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$'
TASA = dict(ge=0, lt=1, max_digits=6, decimal_places=4)
CATEGORIA = Literal['operario', 'oficial', 'peon']


class Estricto(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)


class Obra(Estricto):
    codigo: str = Field(pattern=r'^[A-Z0-9_-]{1,20}$')
    nombre: str = Field(min_length=3, max_length=150)
    ubicacion: str = Field(min_length=3, max_length=200)
    valor: Decimal = Field(gt=0, max_digits=16, decimal_places=2)
    renocc: str | None = Field(default=None, min_length=1, max_length=40)
    centro_costo: str = Field(min_length=1, max_length=20)
    inicio: date
    fin: date | None = None


class Jornal(Estricto):
    categoria: CATEGORIA
    jornal: Decimal = Field(gt=0, max_digits=10, decimal_places=2)
    buc: Decimal = Field(**TASA)
    movilidad: Decimal = Field(ge=0, max_digits=10, decimal_places=2)


class Tasas(Estricto):
    cts: Decimal = Field(**TASA)
    vacaciones: Decimal = Field(**TASA)
    gratificacion: Decimal = Field(**TASA)
    conafovicer: Decimal = Field(**TASA)
    capacitacion: Decimal = Field(**TASA)
    extra_1: Decimal = Field(ge=Decimal('0.25'), lt=3, max_digits=6, decimal_places=4)   # mínimo legal: 25 % y 35 %
    extra_2: Decimal = Field(ge=Decimal('0.35'), lt=3, max_digits=6, decimal_places=4)
    # D-142: altura, asfalto caliente por día y BAE por especialidad (valores 2026 de la tabla CAPECO-FTCCP por defecto)
    altura: Decimal = Field(default=Decimal('0.08'), **TASA)
    asfalto: Decimal = Field(default=Decimal('4.50'), ge=0, max_digits=8, decimal_places=2)
    bae_equipo_mediano: Decimal = Field(default=Decimal('0.08'), **TASA)
    bae_equipo_pesado: Decimal = Field(default=Decimal('0.10'), **TASA)
    bae_electromecanico: Decimal = Field(default=Decimal('0.22'), **TASA)
    bae_soldador_6g: Decimal = Field(default=Decimal('0.25'), **TASA)
    bae_topografo: Decimal = Field(default=Decimal('0.09'), **TASA)
    # D-221 (Tabla 22 de la PLAME): turno nocturno y contacto directo con agua, 20 % del jornal básico por día (configurables); asignación
    # por escolaridad de 30 jornales al año por hijo, fraccionada cada mes o completa en el mes que la empresa elija
    nocturno: Decimal = Field(default=Decimal('0.20'), **TASA)
    agua: Decimal = Field(default=Decimal('0.20'), **TASA)
    escolaridad_jornales: Decimal = Field(default=Decimal('30'), ge=0, le=365, max_digits=5, decimal_places=2)
    escolaridad_pago: Literal['mensual', 'anual'] = 'mensual'
    escolaridad_mes: int = Field(default=3, ge=1, le=12)
    # D-222: feriado laborado — sobretasa sobre el jornal y adicionales sobre la BUC y la BAE del día
    feriado_sobretasa: Decimal = Field(default=Decimal('1.00'), ge=0, le=3, max_digits=6, decimal_places=4)
    feriado_buc: Decimal = Field(default=Decimal('0.10'), **TASA)
    feriado_bae: Decimal = Field(default=Decimal('0.25'), **TASA)


class Tabla(Estricto):
    desde: date
    jornales: list[Jornal] = Field(min_length=3, max_length=3)
    tasas: Tasas

    @model_validator(mode='after')
    def tres_categorias(self):
        if sorted(j.categoria for j in self.jornales) != ['oficial', 'operario', 'peon']:
            raise ValueError('la tabla lleva una fila por categoría: operario, oficial y peón')
        return self


class Tareo(Estricto):
    contrato_id: str = Field(pattern=UUID_RE)
    dias: Decimal = Field(ge=0, le=6, max_digits=3, decimal_places=1)
    horas_1: Decimal = Field(default=Decimal('0'), ge=0, le=12, max_digits=5, decimal_places=2)
    horas_2: Decimal = Field(default=Decimal('0'), ge=0, le=40, max_digits=5, decimal_places=2)
    # D-142: días con riesgo de caída libre y con asfalto caliente (no más que los días laborados) y feriados no laborados de la semana
    dias_altura: Decimal = Field(default=Decimal('0'), ge=0, le=6, max_digits=3, decimal_places=1)
    dias_asfalto: Decimal = Field(default=Decimal('0'), ge=0, le=6, max_digits=3, decimal_places=1)
    feriados: Decimal = Field(default=Decimal('0'), ge=0, le=2, max_digits=3, decimal_places=1)
    # D-221: días en turno nocturno y en contacto directo con agua
    dias_nocturno: Decimal = Field(default=Decimal('0'), ge=0, le=6, max_digits=3, decimal_places=1)
    dias_agua: Decimal = Field(default=Decimal('0'), ge=0, le=6, max_digits=3, decimal_places=1)
    feriados_laborados: Decimal = Field(default=Decimal('0'), ge=0, le=2, max_digits=3, decimal_places=1)   # D-222

    @model_validator(mode='after')
    def dentro_de_los_dias(self):
        if max(self.dias_altura, self.dias_asfalto, self.dias_nocturno, self.dias_agua, self.feriados_laborados) > self.dias:
            raise ValueError('los días con altura, asfalto, turno nocturno, agua o feriado laborado no pasan de los días laborados')
        return self


class Tareos(Estricto):
    lineas: list[Tareo] = Field(max_length=2000)

    @model_validator(mode='after')
    def sin_repetir(self):
        if len({x.contrato_id for x in self.lineas}) < len(self.lineas):
            raise ValueError('cada obrero va una sola vez')
        return self


class Cierre(Estricto):
    obra_id: str = Field(pattern=UUID_RE)
    semana: date


def _modulo(conn) -> None:
    if not eventos.habilitado(conn, 'planillas', date.today().isoformat()):
        raise ErrorNegocio(403, 'MODULO', 'la empresa no tiene contratado el módulo Planillas')


def _lunes(d: date) -> None:
    if d.isoweekday() != 1:
        raise ErrorNegocio(422, 'DATOS', 'la semana de construcción civil empieza el lunes')


def _obra(conn, obra_id: str) -> dict:
    o = repo.obra(conn, obra_id)
    if o is None:
        raise ErrorNegocio(404, 'NO_EXISTE', 'obra inexistente')
    return o


@router.get('/obras')
def listar_obras(token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        return repo.obras(conn)


@router.post('/obras', status_code=201)
def crear_obra(d: Obra, token: str = Depends(token_actual)):
    """Obra del régimen de construcción civil: su costo supera las 50 UIT vigentes al inicio (D. Leg. 727, art. 12)."""
    with transaccion(token) as conn:
        repo.exigir_permiso(conn, 'planillas.trabajador.administrar')
        _modulo(conn)
        p = repo.perfil(conn)
        if p is None or 'construccion' not in p['sectores']:
            raise ErrorNegocio(409, 'SIN_SECTOR', 'el régimen de construcción civil requiere el sector construcción en el perfil laboral')
        if d.fin and d.fin < d.inicio:
            raise ErrorNegocio(422, 'DATOS', 'el fin de la obra no puede ser anterior a su inicio')
        par = repo.parametro_vigente(conn, d.inicio.isoformat())
        if par is None:
            raise ErrorNegocio(409, 'SIN_PARAMETROS', f'no hay UIT vigente al {d.inicio}')
        if d.valor <= par['uit'] * 50:
            raise ErrorNegocio(422, 'DATOS', f"la obra no supera 50 UIT (S/ {par['uit'] * 50:,.2f}): el régimen de construcción civil no aplica")
        if repo.obra_por_codigo(conn, d.codigo):
            raise ErrorNegocio(409, 'DUPLICADO', f'ya existe la obra {d.codigo}')
        centro = repo.centro_id(conn, d.centro_costo)
        if centro is None:
            raise ErrorNegocio(422, 'DATOS', f'el centro de costo {d.centro_costo} no existe')
        x = d.model_dump(exclude={'centro_costo'})
        return repo.obra(conn, repo.crear_obra(conn, {**x, 'inicio': d.inicio.isoformat(), 'fin': d.fin.isoformat() if d.fin else None, 'centro_id': centro}))


@router.get('/tabla')
def ver_tabla(token: str = Depends(token_actual)):
    """Jornal, BUC y movilidad por categoría, y tasas del régimen, por vigencia."""
    with transaccion(token) as conn:
        return repo.tabla_cc(conn)


@router.post('/tabla', status_code=201)
def crear_tabla(d: Tabla, token: str = Depends(token_actual)):
    """Nueva vigencia de la tabla del convenio CAPECO-FTCCP (las anteriores se conservan)."""
    with transaccion(token) as conn:
        repo.exigir_permiso(conn, 'planillas.trabajador.administrar')
        _modulo(conn)
        if any(r['desde'] == d.desde for r in repo.tabla_cc(conn)['tasas']):
            raise ErrorNegocio(409, 'DUPLICADO', f'ya hay una tabla vigente desde el {d.desde}')
        repo.crear_tabla_cc(conn, d.desde.isoformat(), [j.model_dump() for j in d.jornales], d.tasas.model_dump())
        return repo.tabla_cc(conn)


@router.get('/tareo/{obra_id}/{semana}')
def ver_tareo(obra_id: str = Path(pattern=UUID_RE), semana: date = Path(), token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        _lunes(semana)
        _obra(conn, obra_id)
        return list(repo.tareo(conn, obra_id, semana.isoformat()).values())


@router.put('/tareo/{obra_id}/{semana}')
def guardar_tareo(d: Tareos, obra_id: str = Path(pattern=UUID_RE), semana: date = Path(), token: str = Depends(token_actual)):
    """Días laborados (hasta 6) y horas extra de cada obrero en la semana; se reemplaza mientras la planilla esté abierta."""
    with transaccion(token) as conn:
        repo.exigir_permiso(conn, 'planillas.planilla.cerrar')
        _modulo(conn)
        _lunes(semana)
        _obra(conn, obra_id)
        if repo.semana_cerrada(conn, obra_id, semana.isoformat()):
            raise ErrorNegocio(409, 'CERRADA', f'la planilla de la semana del {semana} ya está cerrada')
        hasta = semana + timedelta(days=6)
        vigentes = {k['id'] for k in repo.obreros_de_la_semana(conn, obra_id, semana.isoformat(), hasta.isoformat())}
        for x in d.lineas:
            if x.contrato_id not in vigentes:
                raise ErrorNegocio(422, 'DATOS', f'el contrato {x.contrato_id} no es de un obrero de la obra vigente en esa semana')
        repo.guardar_tareo(conn, obra_id, semana.isoformat(), [x.model_dump() for x in d.lineas])
        return list(repo.tareo(conn, obra_id, semana.isoformat()).values())


CERO = {'dias': Decimal('0'), 'horas_1': Decimal('0'), 'horas_2': Decimal('0'), 'dias_altura': Decimal('0'), 'dias_asfalto': Decimal('0'), 'feriados': Decimal('0'),
        'dias_nocturno': Decimal('0'), 'dias_agua': Decimal('0'),
        'feriados_laborados': Decimal('0')}
TOTALES = ('basico', 'dominical', 'buc', 'horas_extra', 'altura', 'bae', 'feriados', 'feriado_laborado', 'nocturno', 'agua', 'movilidad', 'escolaridad', 'asfalto', 'afecta', 'onp', 'afp', 'conafovicer', 'renta5', 'neto', 'essalud', 'capacitacion', 'cts',
           'vacaciones', 'gratificacion', 'bonificacion')


def _lunes_del_mes(d: date) -> int:
    """Semanas de planilla que empiezan en el mes de d (sus lunes)."""
    x, n = d.replace(day=1), 0
    while x.month == d.month:
        n += x.weekday() == 0
        x += timedelta(days=1)
    return n


def _calcular(conn, obra_id: str, semana: date) -> list[dict]:
    hasta = semana + timedelta(days=6)
    p = repo.parametro_vigente(conn, hasta.isoformat())
    tabla, tasas = repo.tabla_vigente(conn, hasta.isoformat())
    if p is None or tasas is None or len(tabla) < 3:
        raise ErrorNegocio(409, 'SIN_PARAMETROS', f'no hay parámetros de planilla y tabla de construcción civil vigentes al {hasta}')
    tareo, lineas = repo.tareo(conn, obra_id, semana.isoformat()), []
    cierre = semana.month if (semana + timedelta(days=7)).month != semana.month else None   # D-221: la semana que cierra el mes
    for k in repo.obreros_de_la_semana(conn, obra_id, semana.isoformat(), hasta.isoformat()):
        afp = repo.afp_vigente(conn, k['afp'], hasta.isoformat()[:7]) if k['pension'] == 'AFP' else None
        if k['pension'] == 'AFP' and afp is None:
            raise ErrorNegocio(409, 'SIN_PARAMETROS', f"no hay tasas de {k['afp']} vigentes")
        q = repo.quinta_construccion(conn, k['trabajador_id'], hasta.isoformat())
        # P-75 (D-240): la escolaridad mensual se paga en proporción a los días laborados en las semanas del mes (6 días por semana)
        mes = (repo.dias_mes_construccion(conn, k['trabajador_id'], semana.strftime('%Y-%m')), 6 * _lunes_del_mes(semana)) if cierre else None
        x = construccion.linea(tabla[k['categoria']], tasas, tareo.get(k['id'], CERO), p, k, afp, q, cierre, mes)
        lineas.append({'contrato_id': k['id'], 'trabajador_id': k['trabajador_id'], 'numero_documento': k['numero_documento'], 'nombre': k['nombre'],
                       'categoria': k['categoria'], 'pension': k['pension'], 'afp_nombre': k['afp'], **x})
    return lineas


def _resumen(o: dict, semana: date, lineas: list[dict], extra: dict | None = None) -> dict:
    vista = [{k: v for k, v in x.items() if k != 'trabajador_id'} for x in lineas]
    return {**(extra or {}), 'obra': o['codigo'], 'semana': semana, 'hasta': semana + timedelta(days=6), 'lineas': vista,
            'totales': {c: sum((x[c] for x in lineas), Decimal('0.00')) for c in TOTALES}}


@router.get('/semanas/previa')
def previa(obra_id: str = Query(pattern=UUID_RE), semana: date = Query(), token: str = Depends(token_actual)):
    """La planilla semanal de la obra calculada con el tareo registrado, sin cerrarla. La renta de 5.ª no se calcula aquí (P-75)."""
    with transaccion(token) as conn:
        _modulo(conn)
        _lunes(semana)
        o = _obra(conn, obra_id)
        if repo.semana_cerrada(conn, obra_id, semana.isoformat()):
            raise ErrorNegocio(409, 'CERRADA', f'la planilla de la semana del {semana} ya está cerrada')
        return _resumen(o, semana, _calcular(conn, obra_id, semana))


@router.post('/semanas', status_code=201)
def cerrar(d: Cierre, token: str = Depends(token_actual)):
    """Cierra la planilla semanal de la obra (documento PCC): asiento con el centro de costo de la obra y neto por pagar de cada obrero."""
    with transaccion(token) as conn:
        repo.exigir_permiso(conn, 'planillas.planilla.cerrar')
        _modulo(conn)
        _lunes(d.semana)
        o = _obra(conn, d.obra_id)
        if repo.semana_cerrada(conn, d.obra_id, d.semana.isoformat()):
            raise ErrorNegocio(409, 'CERRADA', f'la planilla de la semana del {d.semana} ya está cerrada')
        lineas = [x for x in _calcular(conn, d.obra_id, d.semana) if x['dias'] > 0]
        if not lineas:
            raise ErrorNegocio(409, 'SIN_TAREO', 'registre el tareo de la semana: ningún obrero tiene días laborados')
        hasta = (d.semana + timedelta(days=6)).isoformat()
        doc = repo.crear_semana(conn, d.obra_id, d.semana.isoformat(), hasta, lineas)
        destino = repo.centro_destino(conn, o['centro_costo'])
        f = lambda v: format(v, 'f')
        publicadas = [{'cc': o['centro_costo'], 'anexo': x['trabajador_id'], 'remuneracion': f(x['afecta']), 'movilidad': f(x['movilidad']), 'essalud': f(x['essalud']),
                       'capacitacion': f(x['capacitacion']), 'gratificacion': f(x['gratificacion'] + x['bonificacion']), 'cts': f(x['cts']),
                       'vacaciones': f(x['vacaciones']), 'neto': f(x['neto']), 'onp': f(x['onp']), 'afp': f(x['afp']), 'conafovicer': f(x['conafovicer']),
                       'quinta': f(x['renta5']), 'asfalto': f(x['asfalto']), 'escolaridad': f(x['escolaridad']),
                       'destino': f(x['afecta'] + x['movilidad'] + x['asfalto'] + x['escolaridad'] + x['essalud'] + x['capacitacion'] + x['gratificacion'] + x['bonificacion'] + x['cts']
                                    + x['vacaciones']) if destino else '0'}
                      for x in lineas]
        carteras = [{'lado': 'pagar', 'clase': 'remuneracion', 'tercero_id': x['trabajador_id'], 'comprobante': f"Obra {o['codigo']} {d.semana}", 'fecha': hasta,
                     'moneda': 'PEN', 'total': f(x['neto']), 'signo': 1} for x in lineas if x['neto'] > 0]
        _, r = eventos.publicar(conn, 'planillas.construccion', doc, {'lineas': publicadas, 'carteras': carteras,
                                                                      'glosa': f"Planilla de construcción civil {o['codigo']} semana {d.semana}"}, hasta)
        if 'contabilidad' in r and r['contabilidad']['asiento_id'] is None:
            raise ErrorNegocio(409, 'SIN_ASIENTO', 'la planilla de construcción civil no genera asiento con la plantilla vigente')
        s = repo.semana(conn, doc)
        return {**_resumen(o, d.semana, repo.lineas_semana(conn, doc), {'id': doc, 'registro': s['registro']}), 'asiento_id': r.get('contabilidad', {}).get('asiento_id')}


@router.get('/semanas')
def listar_semanas(token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        return repo.semanas(conn)


@router.get('/semanas/{semana_id}')
def ver_semana(semana_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        s = repo.semana(conn, semana_id)
        if s is None:
            raise ErrorNegocio(404, 'NO_EXISTE', 'planilla semanal inexistente')
        return {**s, 'lineas': repo.lineas_semana(conn, semana_id)}


@router.get('/semanas/{semana_id}/boletas')
def descargar_boletas(semana_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    """Boletas de pago de la planilla semanal de la obra en PDF, una por obrero (D-138)."""
    with transaccion(token) as conn:
        s = repo.semana(conn, semana_id)
        if s is None:
            raise ErrorNegocio(404, 'NO_EXISTE', 'planilla semanal inexistente')
        pdf = boletas.pdf_semanal(repo.empresa(conn), s, repo.lineas_semana(conn, semana_id))
    return Response(pdf, media_type='application/pdf', headers={'Content-Disposition': f'inline; filename="boletas-{s["obra"]}-{s["semana"]}.pdf"'})
