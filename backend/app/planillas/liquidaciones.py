"""Planillas P.4b (D-137): liquidación de beneficios sociales al cese. CTS trunca, gratificación trunca con su bonificación y vacaciones
truncas y pendientes; aplica lo que queda de cada provisión del trabajador y deja el total por pagar en Tesorería."""
from datetime import date
from decimal import Decimal

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, ConfigDict, Field

from app.comun.errores import ErrorNegocio
from app.comun.sesion import token_actual
from app.db import transaccion
from app.planillas import beneficios as calc
from app.planillas import repositorio as repo
from app.plataforma import eventos

router = APIRouter(prefix='/api/planillas/liquidaciones', tags=['planillas'])
CERO = Decimal('0.00')
UUID_RE = r'^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$'


class Liquidacion(BaseModel):
    model_config = ConfigDict(extra='forbid')
    contrato_id: str = Field(pattern=UUID_RE)
    vacaciones_pendientes: int = Field(default=0, ge=0, le=90)      # días de récords ya ganados y no gozados


def _calcular(conn, contrato_id: str, pendientes: int) -> tuple[dict, list[str]]:
    if not eventos.habilitado(conn, 'planillas', date.today().isoformat()):
        raise ErrorNegocio(403, 'MODULO', 'la empresa no tiene contratado el módulo Planillas')
    k = repo.contrato(conn, contrato_id)
    if k is None:
        raise ErrorNegocio(404, 'NO_EXISTE', 'contrato inexistente')
    cese = k['cese']
    if cese is None:
        raise ErrorNegocio(409, 'SIN_CESE', 'el contrato no tiene cese registrado')
    if k['regimen'] == 'construccion':
        raise ErrorNegocio(409, 'REGIMEN', 'el obrero de construcción civil cobra sus beneficios en la planilla semanal (P-75)')
    if k['pago'] == 'domicilio':
        raise ErrorNegocio(409, 'REGIMEN', 'trabajo a domicilio: la liquidación espera los porcentajes de P-72')
    if repo.planilla_del_periodo(conn, cese.isoformat()[:7]) is None:
        raise ErrorNegocio(409, 'PLANILLA_ABIERTA', f'cierre primero la planilla de {cese.isoformat()[:7]}, mes del cese')
    p = repo.parametro_vigente(conn, cese.isoformat())
    if p is None:
        raise ErrorNegocio(409, 'SIN_PARAMETROS', f'no hay parámetros de planilla vigentes al {cese}')
    perfil = repo.perfil(conn)
    avisos, reg = [], k['regimen']
    asig = p['rmv'] * Decimal('0.10') if k['asignacion_familiar'] else CERO
    if k['pago'] == 'destajo':                                         # promedio del destajo de los seis meses al cese
        ultimos = [f'{x.year}-{x.month:02d}' for x in (calc.sumar_meses(cese.replace(day=1), -i) for i in range(6))]
        ac = repo.acumulado_semestre(conn, contrato_id, ultimos)
        base = ac['destajo'] / ac['meses_destajo'] if ac['meses_destajo'] else CERO
    else:
        base = k['remuneracion']
    computable = calc.r2(base + asig)
    prorratea = reg == 'agrario' and k['prorratea']                   # gratificación y CTS ya pagadas cada mes
    # gratificación trunca: meses calendario completos del semestre en curso, si no se pagó ya en su oportunidad
    gp = calc.semestre_grati(cese)
    gd, gh = calc.semestre(gp)
    grati_meses = calc.tiempo(gd, gh, k['ingreso'], cese)[0]
    if prorratea or repo.gratificacion_pagada(conn, contrato_id, gp) is not None:
        grati_meses = 0
    tasa = p['essalud_agrario'] if reg == 'agrario' and not (perfil and perfil['agraria_grande']) else p['essalud']
    grati, bonif = calc.gratificacion(reg, computable, grati_meses, tasa)
    # CTS trunca: desde el inicio del semestre de depósito en curso, con 1/6 de la última gratificación percibida
    cp = calc.semestre_cts(cese)
    cd, ch = calc.semestre(cp)
    cts_meses, cts_dias = (0, 0) if prorratea else calc.tiempo(cd, ch, k['ingreso'], cese)
    anterior = f"{int(cp[:4]) - 1}-11" if cp[5:] == '05' else f'{cp[:4]}-05'
    ad, ah = calc.semestre(anterior)
    if not prorratea and reg in ('general', 'pequena', 'agrario') and calc.tiempo(ad, ah, k['ingreso'], cese) != (0, 0) \
            and not repo.cts_depositada(conn, contrato_id, anterior):
        avisos.append(f'CTS de {anterior} no depositada: va aparte del cálculo trunco')
    ultima = repo.ultima_gratificacion(conn, contrato_id) or CERO
    cts = calc.cts(reg, computable, calc.r2(ultima / 6), cts_meses, cts_dias)
    # vacaciones truncas: desde el último aniversario, con un mes de servicios como mínimo; pendientes: días indicados
    vac_meses, vac_dias = calc.record(calc.ultimo_aniversario(k['ingreso'], cese), cese)
    if calc.record(k['ingreso'], cese)[0] < 1:
        vac_meses, vac_dias = 0, 0
    truncas = calc.vacaciones(reg, computable, vac_meses, vac_dias)
    pend = calc.r2(computable / 30 * pendientes)
    if truncas + pend > 0:
        avisos.append('vacaciones sin retención de pensiones ni de 5.ª categoría (P-78)')
    prov = repo.provisiones_trabajador(conn, contrato_id)
    x = {'contrato_id': contrato_id, 'trabajador_id': k['trabajador_id'], 'numero_documento': k['numero_documento'], 'nombre': k['nombre'], 'regimen': reg,
         'centro_costo': k['centro_costo'], 'ingreso': k['ingreso'], 'cese': cese, 'computable': computable,
         'cts_meses': cts_meses, 'cts_dias': cts_dias, 'cts': cts, 'grati_meses': grati_meses, 'gratificacion': grati, 'bonificacion': bonif,
         'vac_meses': vac_meses, 'vac_dias': vac_dias, 'vacaciones_truncas': truncas, 'vac_pendientes_dias': pendientes, 'vacaciones_pendientes': pend,
         'grati_provisionado': calc.r2(prov['gratificacion']), 'cts_provisionado': calc.r2(prov['cts']), 'vac_provisionado': calc.r2(prov['vacaciones'])}
    x['total'] = cts + grati + bonif + truncas + pend
    return x, avisos


def _vista(x: dict, avisos: list[str], extra: dict | None = None) -> dict:
    return {**(extra or {}), **{c: v for c, v in x.items() if c != 'trabajador_id'}, 'avisos': avisos}


@router.get('/previa')
def previa(contrato_id: str = Query(pattern=UUID_RE), vacaciones_pendientes: int = Query(default=0, ge=0, le=90), token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        x, avisos = _calcular(conn, contrato_id, vacaciones_pendientes)
        return _vista(x, avisos)


@router.post('', status_code=201)
def liquidar(d: Liquidacion, token: str = Depends(token_actual)):
    """Cierra la liquidación del trabajador cesado: asiento que aplica sus provisiones y el total por pagar en Tesorería."""
    with transaccion(token) as conn:
        repo.exigir_permiso(conn, 'planillas.planilla.cerrar')
        x, avisos = _calcular(conn, d.contrato_id, d.vacaciones_pendientes)
        if repo.liquidacion_de(conn, d.contrato_id):
            raise ErrorNegocio(409, 'DUPLICADO', f"la liquidación de {x['nombre']} ya está registrada")
        if x['total'] == 0:
            raise ErrorNegocio(409, 'SIN_IMPORTE', f"{x['nombre']} no tiene beneficios por liquidar")
        fecha = x['cese'].isoformat()
        doc, registro = repo.crear_liquidacion(conn, fecha, {**x, 'cese': fecha})
        f = lambda v: format(v, 'f')
        g, c, v = x['gratificacion'] + x['bonificacion'], x['cts'], x['vacaciones_truncas'] + x['vacaciones_pendientes']
        aj = {'grati': g - x['grati_provisionado'], 'cts': c - x['cts_provisionado'], 'vac': v - x['vac_provisionado']}
        linea = {'cc': x['centro_costo'], 'anexo': x['trabajador_id'], 'gratificacion': f(g), 'cts': f(c), 'vacaciones': f(v), 'total': f(x['total']),
                 **{f'{n}_mas': f(max(a, CERO)) for n, a in aj.items()}, **{f'{n}_menos': f(max(-a, CERO)) for n, a in aj.items()}}
        cartera = {'lado': 'pagar', 'clase': 'remuneracion', 'tercero_id': x['trabajador_id'], 'comprobante': f'Liquidación {registro}', 'fecha': fecha,
                   'moneda': 'PEN', 'total': f(x['total']), 'signo': 1}
        _, r = eventos.publicar(conn, 'planillas.liquidacion', doc, {'lineas': [linea], 'carteras': [cartera], 'glosa': f"Liquidación de {x['nombre']}"}, fecha)
        if 'contabilidad' in r and r['contabilidad']['asiento_id'] is None:
            raise ErrorNegocio(409, 'SIN_ASIENTO', 'la liquidación no genera asiento con la plantilla vigente')
        return _vista(x, avisos, {'id': doc, 'registro': registro, 'asiento_id': r.get('contabilidad', {}).get('asiento_id')})


@router.get('')
def listar(token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        return repo.liquidaciones(conn)
