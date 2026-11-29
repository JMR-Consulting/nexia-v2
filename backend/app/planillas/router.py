"""Planillas, bloques P.1 y P.2 (contrato de Planillas v0.1, D-128): parámetros legales, trabajadores y contratos, novedades del mes,
planilla mensual con aportes, renta de 5.ª y provisiones, cierre con asiento (si hay Contabilidad) y boletas."""
from calendar import monthrange
from datetime import date
from decimal import Decimal
from typing import Literal

from fastapi import APIRouter, Depends, Path, Query
from fastapi.responses import Response
from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.comun.errores import ErrorNegocio
from app.comun.sesion import token_actual
from app.db import transaccion
from app.planillas import boletas, calculo
from app.planillas import repositorio as repo
from app.plataforma import eventos

router = APIRouter(prefix='/api/planillas', tags=['planillas'])
UUID_RE = r'^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$'
PERIODO = r'^[0-9]{4}-(0[1-9]|1[0-2])$'
TASA = dict(gt=0, lt=1, max_digits=6, decimal_places=4)
AFP = Literal['HABITAT', 'INTEGRA', 'PRIMA', 'PROFUTURO']


class Estricto(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)


class Parametro(Estricto):
    desde: date
    uit: Decimal = Field(gt=0, max_digits=10, decimal_places=2)
    rmv: Decimal = Field(gt=0, max_digits=10, decimal_places=2)
    essalud: Decimal = Field(**TASA)
    onp: Decimal = Field(**TASA)
    afp_aporte: Decimal = Field(**TASA)
    sis: Decimal = Field(default=Decimal('15.00'), gt=0, max_digits=10, decimal_places=2)   # aporte mensual del empleador al SIS


class TasaAfp(Estricto):
    afp: AFP
    desde: str = Field(pattern=PERIODO)
    comision_flujo: Decimal = Field(ge=0, lt=1, max_digits=6, decimal_places=4)
    prima: Decimal = Field(ge=0, lt=1, max_digits=6, decimal_places=4)
    tope_prima: Decimal = Field(gt=0, max_digits=12, decimal_places=2)


class Trabajador(Estricto):
    tipo_documento: Literal['1', '4', '7', 'A']                             # DNI, carné de extranjería, pasaporte, cédula diplomática
    numero_documento: str = Field(pattern=r'^[0-9A-Z]{8,12}$')
    nombre: str = Field(min_length=3, max_length=150)


class Contrato(Estricto):
    trabajador: Trabajador
    regimen: Literal['general', 'pequena', 'micro']
    cargo: str = Field(min_length=1, max_length=80)
    centro_costo: str = Field(min_length=1, max_length=20)
    pago: Literal['mensual', 'destajo', 'domicilio'] = 'mensual'          # D-130: a destajo (taller) o trabajo a domicilio, con remuneración 0
    remuneracion: Decimal = Field(ge=0, max_digits=12, decimal_places=2)
    asignacion_familiar: bool = False
    pension: Literal['ONP', 'AFP']
    afp: AFP | None = None
    comision: Literal['flujo', 'mixta'] | None = None
    cuspp: str | None = Field(default=None, pattern=r'^[0-9A-Z]{12}$')
    salud: Literal['essalud', 'sis'] = 'essalud'
    ingreso: date

    @model_validator(mode='after')
    def pension_coherente(self):
        if (self.pension == 'AFP') != (self.afp is not None and self.comision is not None):
            raise ValueError('el afiliado a AFP lleva su AFP y su tipo de comisión; el de ONP, ninguno')
        if (self.pago == 'mensual') != (self.remuneracion > 0):
            raise ValueError('el contrato mensual lleva su remuneración; el de destajo o a domicilio, 0: su remuneración es el destajo del mes')
        if self.salud == 'sis' and self.regimen != 'micro':
            raise ValueError('el SIS semicontributivo es solo para trabajadores de microempresa')
        if self.trabajador.tipo_documento == '1' and not (len(self.trabajador.numero_documento) == 8 and self.trabajador.numero_documento.isdigit()):
            raise ValueError('el DNI tiene 8 dígitos')
        return self


class Cese(Estricto):
    fecha: date


class Novedad(Estricto):
    contrato_id: str = Field(pattern=UUID_RE)
    faltas: Decimal = Field(default=Decimal('0'), ge=0, le=30, max_digits=5, decimal_places=2)
    tardanza: int = Field(default=0, ge=0, le=20_000)
    horas_25: Decimal = Field(default=Decimal('0'), ge=0, le=200, max_digits=6, decimal_places=2)
    horas_35: Decimal = Field(default=Decimal('0'), ge=0, le=200, max_digits=6, decimal_places=2)
    otros_ingresos: Decimal = Field(default=Decimal('0'), ge=0, max_digits=12, decimal_places=2)
    adelantos: Decimal = Field(default=Decimal('0'), ge=0, max_digits=12, decimal_places=2)


class Novedades(Estricto):
    novedades: list[Novedad] = Field(max_length=2000)

    @model_validator(mode='after')
    def sin_repetir(self):
        if len({n.contrato_id for n in self.novedades}) < len(self.novedades):
            raise ValueError('cada contrato va una sola vez')
        return self


class Cierre(Estricto):
    periodo: str = Field(pattern=PERIODO)


def _modulo(conn) -> None:
    if not eventos.habilitado(conn, 'planillas', date.today().isoformat()):
        raise ErrorNegocio(403, 'MODULO', 'la empresa no tiene contratado el módulo Planillas')


def _limites(periodo: str) -> tuple[str, str]:
    a, m = int(periodo[:4]), int(periodo[5:])
    return f'{periodo}-01', date(a, m, monthrange(a, m)[1]).isoformat()


@router.get('/parametros')
def ver_parametros(token: str = Depends(token_actual)):
    """Valores legales por vigencia y tasas de las AFP por mes de devengue."""
    with transaccion(token) as conn:
        return {'parametros': repo.parametros(conn), 'afp': repo.tasas_afp(conn)}


@router.post('/parametros', status_code=201)
def crear_parametro(d: Parametro, token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        repo.exigir_permiso(conn, 'planillas.trabajador.administrar')
        _modulo(conn)
        repo.crear_parametro(conn, {**d.model_dump(), 'desde': d.desde.isoformat()})
        return {'parametros': repo.parametros(conn), 'afp': repo.tasas_afp(conn)}


@router.post('/afp', status_code=201)
def crear_tasa_afp(d: TasaAfp, token: str = Depends(token_actual)):
    """Tasas de una AFP desde un mes de devengue (las publica la SBS cada mes)."""
    with transaccion(token) as conn:
        repo.exigir_permiso(conn, 'planillas.trabajador.administrar')
        _modulo(conn)
        repo.crear_afp(conn, d.model_dump())
        return {'parametros': repo.parametros(conn), 'afp': repo.tasas_afp(conn)}


@router.get('/contratos')
def listar_contratos(token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        return repo.contratos(conn)


@router.post('/contratos', status_code=201)
def crear_contrato(d: Contrato, token: str = Depends(token_actual)):
    """Contrato del trabajador. Si el documento ya está entre los terceros se usa ese tercero y se marca como trabajador."""
    with transaccion(token) as conn:
        repo.exigir_permiso(conn, 'planillas.trabajador.administrar')
        _modulo(conn)
        centro = repo.centro_id(conn, d.centro_costo)
        if centro is None:
            raise ErrorNegocio(422, 'DATOS', f'el centro de costo {d.centro_costo} no existe')
        t = repo.trabajador(conn, d.trabajador.tipo_documento, d.trabajador.numero_documento)
        if t is None:
            tid = repo.crear_trabajador(conn, d.trabajador.tipo_documento, d.trabajador.numero_documento, d.trabajador.nombre)
        else:
            tid = t['id']
            if not t['es_trabajador']:
                repo.marcar_trabajador(conn, tid)
        x = d.model_dump(exclude={'trabajador', 'centro_costo'})
        return repo.contrato(conn, repo.crear_contrato(conn, {**x, 'ingreso': d.ingreso.isoformat(), 'trabajador_id': tid, 'centro_id': centro}))


@router.put('/contratos/{contrato_id}/cese')
def cesar_contrato(d: Cese, contrato_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        repo.exigir_permiso(conn, 'planillas.trabajador.administrar')
        _modulo(conn)
        k = repo.contrato(conn, contrato_id)
        if k is None:
            raise ErrorNegocio(404, 'NO_EXISTE', 'contrato inexistente')
        if k['cese'] is not None:
            raise ErrorNegocio(409, 'ESTADO', f"el contrato ya cesó el {k['cese']}")
        if d.fecha < k['ingreso']:
            raise ErrorNegocio(422, 'DATOS', f"el cese no puede ser antes del ingreso ({k['ingreso']})")
        ultima = repo.ultima_cerrada(conn)
        if ultima and d.fecha.isoformat()[:7] <= ultima:
            raise ErrorNegocio(409, 'CERRADA', f'la planilla de {ultima} ya está cerrada: el cese va en un mes posterior')
        repo.cesar(conn, contrato_id, d.fecha.isoformat())
        return repo.contrato(conn, contrato_id)


@router.get('/novedades/{periodo}')
def ver_novedades(periodo: str = Path(pattern=PERIODO), token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        return list(repo.novedades(conn, periodo).values())


@router.put('/novedades/{periodo}')
def guardar_novedades(d: Novedades, periodo: str = Path(pattern=PERIODO), token: str = Depends(token_actual)):
    """Reemplaza las novedades del mes (faltas, tardanzas, horas extra, otros ingresos y adelantos) mientras la planilla esté abierta."""
    with transaccion(token) as conn:
        repo.exigir_permiso(conn, 'planillas.planilla.cerrar')
        _modulo(conn)
        if repo.planilla_del_periodo(conn, periodo):
            raise ErrorNegocio(409, 'CERRADA', f'la planilla de {periodo} ya está cerrada')
        desde, hasta = _limites(periodo)
        vigentes = {k['id'] for k in repo.contratos_del_mes(conn, desde, hasta)}
        for n in d.novedades:
            if n.contrato_id not in vigentes:
                raise ErrorNegocio(422, 'DATOS', f'el contrato {n.contrato_id} no está vigente en {periodo}')
        repo.guardar_novedades(conn, periodo, [n.model_dump() for n in d.novedades])
        return list(repo.novedades(conn, periodo).values())


CERO = {'faltas': Decimal('0'), 'tardanza': 0, 'horas_25': Decimal('0'), 'horas_35': Decimal('0'), 'otros_ingresos': Decimal('0'), 'adelantos': Decimal('0')}
TOTALES = ('afecta', 'onp', 'afp_aporte', 'afp_prima', 'afp_comision', 'renta5', 'adelantos', 'destajo', 'defectos', 'a_cuenta', 'por_retener', 'neto', 'essalud', 'sis', 'gratificacion', 'bonificacion', 'cts', 'vacaciones')


def _calcular(conn, periodo: str) -> list[dict]:
    _modulo(conn)
    desde, hasta = _limites(periodo)
    p = repo.parametro_vigente(conn, hasta)
    if p is None:
        raise ErrorNegocio(409, 'SIN_PARAMETROS', f'no hay parámetros de planilla vigentes en {periodo} (UIT, RMV y tasas)')
    nov, anual = repo.novedades(conn, periodo), repo.acumulado_anual(conn, periodo[:4], periodo)
    destajo = repo.destajo_del_mes(conn, periodo)
    lineas = []
    for k in repo.contratos_del_mes(conn, desde, hasta):
        if k['pago'] == 'domicilio':
            raise ErrorNegocio(409, 'PENDIENTE', f"{k['nombre']} trabaja a domicilio: su cálculo espera los porcentajes de sus beneficios (P-72)")
        if k['pago'] == 'destajo':
            v = destajo.get(k['id'], {'remuneracion': Decimal('0.00'), 'defectos': Decimal('0.00')})
            k = {**k, 'destajo': v['remuneracion'], 'defectos': v['defectos']}
        afp = repo.afp_vigente(conn, k['afp'], periodo) if k['pension'] == 'AFP' else None
        if k['pension'] == 'AFP' and afp is None:
            raise ErrorNegocio(409, 'SIN_PARAMETROS', f"no hay tasas de {k['afp']} vigentes en {periodo}")
        a = anual.get(k['trabajador_id'], {'afecta': Decimal('0'), 'renta5': Decimal('0')})
        x = calculo.linea(periodo, k, nov.get(k['id'], CERO), p, afp, a)
        lineas.append({'contrato_id': k['id'], 'numero_documento': k['numero_documento'], 'nombre': k['nombre'], 'cargo': k['cargo'], 'regimen': k['regimen'],
                       'centro_costo': k['centro_costo'], 'pension': k['pension'], 'afp': k['afp'], **x})
    return lineas


def _resumen(periodo: str, lineas: list[dict], extra: dict | None = None) -> dict:
    return {**(extra or {}), 'periodo': periodo, 'lineas': lineas, 'totales': {c: sum((x[c] for x in lineas), Decimal('0.00')) for c in TOTALES}}


@router.get('/planillas/previa')
def planilla_previa(periodo: str = Query(pattern=PERIODO), token: str = Depends(token_actual)):
    """La planilla del mes calculada con las novedades registradas, sin cerrarla."""
    with transaccion(token) as conn:
        if repo.planilla_del_periodo(conn, periodo):
            raise ErrorNegocio(409, 'CERRADA', f'la planilla de {periodo} ya está cerrada')
        return _resumen(periodo, _calcular(conn, periodo))


@router.post('/planillas', status_code=201)
def cerrar_planilla(d: Cierre, token: str = Depends(token_actual)):
    """Cierra la planilla del mes (documento PLA): las planillas van en orden y una por mes. Con Contabilidad genera el asiento de
    remuneraciones, aportes, retenciones, provisiones de gratificación, CTS y vacaciones, y el destino de los centros que lo tengan."""
    with transaccion(token) as conn:
        repo.exigir_permiso(conn, 'planillas.planilla.cerrar')
        _modulo(conn)
        if repo.planilla_del_periodo(conn, d.periodo):
            raise ErrorNegocio(409, 'CERRADA', f'la planilla de {d.periodo} ya está cerrada')
        ultima = repo.ultima_cerrada(conn)
        if ultima and d.periodo < ultima:
            raise ErrorNegocio(409, 'ORDEN', f'ya está cerrada la planilla de {ultima}: no se cierra un mes anterior')
        lineas = _calcular(conn, d.periodo)
        if not lineas:
            raise ErrorNegocio(409, 'SIN_TRABAJADORES', f'no hay contratos vigentes en {d.periodo}')
        _, hasta = _limites(d.periodo)
        doc = repo.crear_planilla(conn, d.periodo, hasta)
        publicadas, destinos, retener, carteras = [], {}, [], []
        for x in lineas:
            repo.registrar_linea(conn, doc, x['contrato_id'], x)
            k = repo.contrato(conn, x['contrato_id'])
            if x['centro_costo'] not in destinos:
                destinos[x['centro_costo']] = repo.centro_destino(conn, x['centro_costo'])
            costo = x['afecta'] + x['essalud'] + x['sis'] + x['gratificacion'] + x['bonificacion'] + x['cts'] + x['vacaciones']
            f = lambda v: format(v, 'f')
            publicadas.append({'cc': x['centro_costo'], 'anexo': k['trabajador_id'], 'remuneracion': f(x['afecta']), 'essalud': f(x['essalud']), 'sis': f(x['sis']),
                               'onp': f(x['onp']), 'afp': f(x['afp_aporte'] + x['afp_prima'] + x['afp_comision']), 'quinta': f(x['renta5']),
                               'adelantos': f(x['adelantos'] + x['a_cuenta']), 'defectos': f(x['defectos']), 'por_retener': f(x['por_retener']),
                               'neto': f(x['neto']), 'gratificacion': f(x['gratificacion'] + x['bonificacion']),
                               'cts': f(x['cts']), 'vacaciones': f(x['vacaciones']), 'destino': f(costo) if destinos[x['centro_costo']] else '0'})
            if x['por_retener'] > 0:
                retener.append({'dni': x['numero_documento'], 'importe': f(x['por_retener'])})
            if x['neto'] > 0:
                carteras.append({'lado': 'pagar', 'clase': 'remuneracion', 'tercero_id': k['trabajador_id'], 'comprobante': f'Planilla {d.periodo}', 'fecha': hasta,
                                 'moneda': 'PEN', 'total': f(x['neto']), 'signo': 1})
        _, r = eventos.publicar(conn, 'planillas.planilla', doc, {'lineas': publicadas, 'retener': retener, 'carteras': carteras,
                                                                   'glosa': f'Planilla de remuneraciones {d.periodo}'}, hasta)
        if retener and 'confeccion' not in r:
            raise ErrorNegocio(409, 'SIN_CONFECCION', 'hay retenciones del destajo por descontar y el módulo Confección no está activo')
        if (r.get('confeccion') or {}).get('sin_operario'):
            raise ErrorNegocio(409, 'SIN_OPERARIO', f"no hay operario a destajo con DNI {r['confeccion']['sin_operario'][0]} para descontarle lo que falta retener")
        if 'contabilidad' in r and r['contabilidad']['asiento_id'] is None:
            raise ErrorNegocio(409, 'SIN_ASIENTO', 'la planilla no genera asiento con la plantilla vigente')
        return _resumen(d.periodo, repo.lineas(conn, doc), {**repo.planilla(conn, doc), 'asiento_id': r.get('contabilidad', {}).get('asiento_id')})


@router.get('/planillas')
def listar_planillas(token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        return repo.planillas(conn)


@router.get('/planillas/{planilla_id}')
def ver_planilla(planilla_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        p = repo.planilla(conn, planilla_id)
        if p is None:
            raise ErrorNegocio(404, 'NO_EXISTE', 'planilla inexistente')
        return _resumen(p['periodo'], repo.lineas(conn, planilla_id), p)


@router.get('/planillas/{planilla_id}/boletas')
def descargar_boletas(planilla_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    """Boletas de pago de la planilla en PDF, una por trabajador."""
    with transaccion(token) as conn:
        p = repo.planilla(conn, planilla_id)
        if p is None:
            raise ErrorNegocio(404, 'NO_EXISTE', 'planilla inexistente')
        pdf = boletas.pdf(repo.empresa(conn), p, repo.lineas(conn, planilla_id))
    return Response(pdf, media_type='application/pdf', headers={'Content-Disposition': f'inline; filename="boletas-{p["periodo"]}.pdf"'})
