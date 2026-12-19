"""Planillas P.4 (D-136): gratificación de julio y diciembre y depósito de CTS de mayo y noviembre. Ajusta la provisión mensual al
importe real y deja lo de cada trabajador por pagar en Tesorería."""
from datetime import date
from decimal import Decimal
from typing import Literal

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.comun.errores import ErrorNegocio
from app.comun.sesion import lectura, token_actual
from app.db import transaccion
from app.planillas import beneficios as calc
from app.planillas import repositorio as repo
from app.plataforma import eventos

router = APIRouter(prefix='/api/planillas/beneficios', dependencies=[Depends(lectura('planillas.planilla.consultar'))], tags=['planillas'])
CERO = Decimal('0.00')
NOMBRE = {'gratificacion': 'Gratificación', 'cts': 'CTS'}


class Cierre(BaseModel):
    model_config = ConfigDict(extra='forbid')
    tipo: Literal['gratificacion', 'cts']
    periodo: str = Field(pattern=r'^[0-9]{4}-(05|07|11|12)$')

    @model_validator(mode='after')
    def mes_del_tipo(self):
        if (self.tipo == 'gratificacion') != (self.periodo[5:] in ('07', '12')):
            raise ValueError('la gratificación se paga en julio y diciembre; la CTS se deposita en mayo y noviembre')
        return self


def _periodos(desde: date, hasta: date) -> list[str]:
    a, m, salida = desde.year, desde.month, []
    while (a, m) <= (hasta.year, hasta.month):
        salida.append(f'{a}-{m:02d}')
        a, m = (a + 1, 1) if m == 12 else (a, m + 1)
    return salida


def _calcular(conn, tipo: str, periodo: str) -> tuple[list[dict], list[str]]:
    if not eventos.habilitado(conn, 'planillas', date.today().isoformat()):
        raise ErrorNegocio(403, 'MODULO', 'la empresa no tiene contratado el módulo Planillas')
    desde, hasta = calc.semestre(periodo)
    p = repo.parametro_vigente(conn, hasta.isoformat())
    if p is None:
        raise ErrorNegocio(409, 'SIN_PARAMETROS', f'no hay parámetros de planilla vigentes al {hasta}')
    perfil = repo.perfil(conn)
    periodos, lineas, avisos = _periodos(desde, hasta), [], []
    for k in repo.contratos_al(conn, desde.isoformat(), hasta.isoformat()):
        if k['regimen'] in ('micro', 'construccion') or (k['regimen'] == 'agrario' and k['prorratea']):
            continue                                       # sin el beneficio, con su propio cálculo o ya pagado cada mes
        if k['pago'] == 'domicilio':
            avisos.append(f"{k['nombre']}: trabajo a domicilio, espera P-72")
            continue
        meses, dias = calc.tiempo(desde, hasta, k['ingreso'], k['cese'])
        ac = repo.acumulado_semestre(conn, k['id'], periodos)
        asig = p['rmv'] * Decimal('0.10') if k['asignacion_familiar'] else CERO
        base = (ac['destajo'] / ac['meses_destajo'] if ac['meses_destajo'] else CERO) if k['pago'] == 'destajo' else k['remuneracion']
        # remuneraciones complementarias variables (horas extra) percibidas en 3 o más de los 6 meses: su promedio (D. S. 005-2002-TR, art. 3;
        # D. S. 001-97-TR, art. 16); para la gratificación, los seis meses anteriores al de pago; para la CTS, los del semestre
        av = repo.acumulado_semestre(conn, k['id'], calc.seis_meses_antes(periodo) if tipo == 'gratificacion' else periodos)
        variables = calc.r2(av['horas_extra'] / 6) if av['meses_extra'] >= 3 else CERO
        computable = calc.r2(base + asig + variables)
        if tipo == 'gratificacion':
            tasa = calc.tasa_bonificacion(k, p, perfil)
            importe, bonif = calc.gratificacion(k['regimen'], computable, meses, tasa)
            provisionado = calc.r2(ac['gratificacion'])
        else:
            previa = f"{int(periodo[:4]) - 1}-12" if periodo[5:] == '05' else f"{periodo[:4]}-07"
            g = repo.gratificacion_pagada(conn, k['id'], previa)
            gd, gh = calc.semestre(previa)
            if g is None and calc.tiempo(gd, gh, k['ingreso'], k['cese'])[0] > 0:
                avisos.append(f"{k['nombre']}: sin gratificación {previa} registrada; su CTS va sin el sexto de la gratificación")
            importe, bonif = calc.cts(k['regimen'], computable, calc.r2((g or CERO) / 6), meses, dias), CERO
            provisionado = calc.r2(ac['cts'])
        if importe + bonif == 0:
            continue
        lineas.append({'contrato_id': k['id'], 'trabajador_id': k['trabajador_id'], 'numero_documento': k['numero_documento'], 'nombre': k['nombre'],
                       'regimen': k['regimen'], 'centro_costo': k['centro_costo'], 'cts_entidad': k.get('cts_entidad'), 'meses': meses,
                       'dias': dias if tipo == 'cts' else 0, 'computable': computable, 'variables': variables, 'importe': importe, 'bonificacion': bonif, 'provisionado': provisionado,
                       'ajuste': importe + bonif - provisionado})
    return lineas, avisos


def _resumen(tipo: str, periodo: str, lineas: list[dict], avisos: list[str], extra: dict | None = None) -> dict:
    desde, hasta = calc.semestre(periodo)
    vista = [{k: v for k, v in x.items() if k != 'trabajador_id'} for x in lineas]
    return {**(extra or {}), 'tipo': tipo, 'periodo': periodo, 'desde': desde, 'hasta': hasta, 'lineas': vista, 'avisos': avisos,
            'totales': {c: sum((x[c] for x in lineas), CERO) for c in ('importe', 'bonificacion', 'provisionado', 'ajuste')}}


@router.get('/previa')
def previa(tipo: Literal['gratificacion', 'cts'] = Query(), periodo: str = Query(pattern=r'^[0-9]{4}-(05|07|11|12)$'), token: str = Depends(token_actual)):
    Cierre(tipo=tipo, periodo=periodo)
    with transaccion(token) as conn:
        lineas, avisos = _calcular(conn, tipo, periodo)
        return _resumen(tipo, periodo, lineas, avisos)


@router.post('', status_code=201)
def cerrar(d: Cierre, token: str = Depends(token_actual)):
    """Cierra la gratificación o el depósito de CTS del periodo: asiento del ajuste de la provisión y el neto de cada trabajador por pagar."""
    with transaccion(token) as conn:
        repo.exigir_permiso(conn, 'planillas.planilla.cerrar')
        if repo.beneficio_cerrado(conn, d.tipo, d.periodo):
            raise ErrorNegocio(409, 'DUPLICADO', f'la {NOMBRE[d.tipo].lower() if d.tipo != "cts" else "CTS"} de {d.periodo} ya está cerrada')
        lineas, avisos = _calcular(conn, d.tipo, d.periodo)
        if not lineas:
            raise ErrorNegocio(409, 'SIN_TRABAJADORES', f'no hay trabajadores con {NOMBRE[d.tipo].lower() if d.tipo != "cts" else "CTS"} en {d.periodo}')
        fecha = f"{d.periodo}-15"                                       # se paga o deposita hasta el día 15
        doc, registro = repo.crear_beneficio(conn, d.tipo, d.periodo, fecha, lineas)
        f = lambda v: format(v, 'f')
        publicadas = [{'cc': x['centro_costo'], 'anexo': x['trabajador_id'], 'ajuste_mas': f(max(x['ajuste'], CERO)), 'ajuste_menos': f(max(-x['ajuste'], CERO))}
                      for x in lineas]
        carteras = [{'lado': 'pagar', 'clase': d.tipo, 'tercero_id': x['trabajador_id'], 'comprobante': f"{NOMBRE[d.tipo]} {d.periodo}", 'fecha': fecha,
                     'moneda': 'PEN', 'total': f(x['importe'] + x['bonificacion']), 'signo': 1} for x in lineas]
        _, r = eventos.publicar(conn, f'planillas.{d.tipo}', doc, {'lineas': publicadas, 'carteras': carteras,
                                                                  'glosa': f"{NOMBRE[d.tipo]} {d.periodo}"}, fecha)
        ajustes = any(x['ajuste'] for x in lineas)
        if ajustes and 'contabilidad' in r and r['contabilidad']['asiento_id'] is None:
            raise ErrorNegocio(409, 'SIN_ASIENTO', 'el ajuste de la provisión no genera asiento con la plantilla vigente')
        return _resumen(d.tipo, d.periodo, lineas, avisos, {'id': doc, 'registro': registro, 'asiento_id': r.get('contabilidad', {}).get('asiento_id')})


@router.get('')
def listar(token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        return repo.beneficios(conn)
