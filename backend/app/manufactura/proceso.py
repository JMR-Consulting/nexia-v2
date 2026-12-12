"""NEXIA Manufactura: productos en proceso en la 23 (D-171, P-91: Pablo, 02/12).

Las OP abiertas están en proceso y su costo queda en la 23. Al cierre del mes, la 23 de cada OP (con la OP como anexo) se ajusta al costo
acumulado en el libro de costos hasta ese mes, contra la 713101, separado por etapa: «corte» mientras la OP está en corte y «proceso» cuando
alguna prenda ya pasó a la etapa siguiente. Al liquidar, lo que la OP tenía en la 23 sale contra la 713101 (lo hace la liquidación con el mismo
evento). Manufactura guarda lo contabilizado por OP y etapa; la cuenta de cada etapa la pone la plantilla manufactura.proceso, que el contador
puede cambiar (D-213: por defecto 231201 y 231202)."""
from datetime import date
from decimal import Decimal

from fastapi import APIRouter, Depends

from app.comun.errores import ErrorNegocio
from app.comun.sesion import token_actual
from app.db import transaccion
from app.manufactura import repositorio_proceso as repo
from app.manufactura.router import Estricto, _abrir
from app.plataforma import eventos

router = APIRouter(prefix='/api/manufactura', tags=['manufactura'])
ETAPAS = ('corte', 'proceso')


class Cierre(Estricto):
    fecha: date


def publicar(conn, documento_id: str, fecha: str, lineas: list[dict], glosa: str) -> None:
    """Publica el ajuste de la 23 (una línea por OP y etapa: «sube» o «baja») y lo guarda como contabilizado."""
    eventos.publicar(conn, 'manufactura.proceso', documento_id, {
        'lineas': [{'objeto': x['objeto'], f"sube_{x['etapa']}": str(x['importe']) if x['importe'] > 0 else '0',
                    f"baja_{x['etapa']}": str(-x['importe']) if x['importe'] < 0 else '0'} for x in lineas], 'glosa': glosa}, fecha, solo=('contabilidad',))
    repo.registrar(conn, documento_id, fecha, lineas)


def ajustes(conn, periodo: str) -> list[dict]:
    """Lo que hay que subir o bajar en la 23 por OP y etapa para que quede igual al costo acumulado de las OP vigentes."""
    actual = {(x['op_id'], x['etapa']): x['importe'] for x in repo.en_23(conn)}
    lineas = []
    for o in repo.ops(conn, periodo):
        vigente = o['estado'] in ('abierta', 'en_proceso')
        meta = {'proceso' if o['paso_corte'] else 'corte': o['costo']} if vigente and o['costo'] > 0 else {}
        for etapa in ETAPAS:
            dif = meta.get(etapa, Decimal('0.00')) - actual.get((o['id'], etapa), Decimal('0.00'))
            if dif:
                lineas.append({'op_id': o['id'], 'op': o['registro'], 'objeto': o['objeto'], 'etapa': etapa, 'antes': actual.get((o['id'], etapa), Decimal('0.00')),
                               'ahora': meta.get(etapa, Decimal('0.00')), 'importe': dif})
    return lineas


@router.post('/proceso', status_code=201)
def cerrar(d: Cierre, token: str = Depends(token_actual)):
    """Cierre del mes: lleva a la 23 el costo de las OP en proceso, contra la 713101."""
    with transaccion(token) as conn:
        fecha = d.fecha.isoformat()
        _abrir(conn, fecha)
        if not eventos.habilitado(conn, 'contabilidad', fecha):
            raise ErrorNegocio(409, 'MODULO', 'la 23 se ajusta con un asiento: la empresa no tiene contratado el módulo Contabilidad')
        lineas = ajustes(conn, fecha[:7])
        if not lineas:
            raise ErrorNegocio(409, 'SIN_CAMBIOS', 'la 23 ya está igual al costo de las OP en proceso')
        doc = repo.documento(conn, fecha)
        publicar(conn, doc, fecha, lineas, f'Productos en proceso al {fecha}')
        return {'fecha': fecha, 'ajustes': [{k: x[k] for k in ('op', 'etapa', 'antes', 'ahora', 'importe')} for x in lineas],
                'en_23': repo.en_23(conn), 'cierres': repo.cierres(conn)}


@router.get('/proceso')
def ver(token: str = Depends(token_actual)):
    """Lo que cada OP tiene hoy en la 23 y los cierres hechos."""
    with transaccion(token) as conn:
        _abrir(conn, date.today().isoformat(), permiso=False)
        return {'en_23': repo.en_23(conn), 'cierres': repo.cierres(conn), 'pendiente': [
            {k: x[k] for k in ('op', 'etapa', 'antes', 'ahora', 'importe')} for x in ajustes(conn, date.today().isoformat()[:7])]}
