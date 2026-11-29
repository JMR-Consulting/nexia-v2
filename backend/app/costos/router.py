"""Costos (D-109): órdenes y proyectos de costo, su libro por componente y su cierre."""
from datetime import date, timedelta
from decimal import Decimal
from typing import Literal

from fastapi import APIRouter, Depends, Path, Query
from pydantic import BaseModel, ConfigDict, Field

from app.comun.errores import ErrorNegocio
from app.comun.sesion import token_actual
from app.costos import repositorio as repo
from app.db import transaccion
from app.plataforma import eventos

router = APIRouter(prefix='/api/costos', tags=['costos'])
UUID_RE = r'^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$'


class ObjetoNuevo(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)
    codigo: str = Field(pattern=r'^[A-Z0-9_-]{2,30}$')
    nombre: str = Field(min_length=1, max_length=200)
    tipo: Literal['proyecto', 'orden_servicio'] = 'proyecto'
    centro_costo: str = Field(pattern=r'^[A-Z0-9_]{1,12}$')


@router.get('/objetos')
def listar(estado: Literal['abierto', 'cerrado'] | None = None, token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        return repo.objetos(conn, estado)


@router.post('/objetos', status_code=201)
def crear(d: ObjetoNuevo, token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        repo.exigir_permiso(conn)
        cc = repo.centro(conn, d.centro_costo)
        if cc is None:
            raise ErrorNegocio(404, 'NO_EXISTE', f'centro de costo inexistente: {d.centro_costo}')
        if repo.existe(conn, d.codigo):
            raise ErrorNegocio(409, 'EXISTE', f'ya existe la orden o proyecto {d.codigo}')
        return repo.objeto(conn, repo.crear(conn, d.codigo, d.nombre, d.tipo, cc))


@router.get('/objetos/{objeto_id}')
def detalle(objeto_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        o = repo.objeto(conn, objeto_id)
        if o is None:
            raise ErrorNegocio(404, 'NO_EXISTE', 'orden o proyecto inexistente')
        return {**o, 'componentes': repo.componentes(conn, objeto_id), 'movimientos': repo.movimientos(conn, objeto_id)}


@router.post('/objetos/{objeto_id}/cerrar')
def cerrar(objeto_id: str = Path(pattern=UUID_RE), periodo: str = Query(default=None, pattern=r'^[0-9]{4}-(0[1-9]|1[0-2])$'),
           token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        repo.exigir_permiso(conn)
        o = repo.objeto(conn, objeto_id)
        if o is None:
            raise ErrorNegocio(404, 'NO_EXISTE', 'orden o proyecto inexistente')
        if o['estado'] != 'abierto':
            raise ErrorNegocio(409, 'ESTADO', f"la orden {o['codigo']} ya está {o['estado']}")
        repo.cerrar(conn, objeto_id, periodo or date.today().isoformat()[:7])
        return repo.objeto(conn, objeto_id)


# ---- D-119: reparto del CIF del periodo por minutos estándar ----
class Distribucion(BaseModel):
    model_config = ConfigDict(extra='forbid')
    periodo: str = Field(pattern=r'^[0-9]{4}-(0[1-9]|1[0-2])$')
    capacidad_minutos: Decimal = Field(gt=0, max_digits=12, decimal_places=2)   # minutos estándar de la capacidad normal del mes


def _reparto(total: Decimal, bases: list[dict]) -> list[Decimal]:
    """Mismo reparto que exige el motor (308): proporcional a la base, redondeado a céntimos, el último toma la diferencia."""
    suma, acum, r = sum(b['minutos'] for b in bases), Decimal('0'), []
    for i, b in enumerate(bases):
        v = total - acum if i == len(bases) - 1 else (total * b['minutos'] / suma).quantize(Decimal('0.01'))
        acum += v
        r.append(v)
    return r


@router.post('/cif/distribuir', status_code=201)
def distribuir_cif(d: Distribucion, token: str = Depends(token_actual)):
    """Reparte el CIF del periodo entre las órdenes por sus minutos estándar: el variable completo; el fijo a la tasa
    CIF fijo ÷ máx(capacidad normal, minutos reales); lo no absorbido sale como gasto del periodo (NIC 2 p. 13)."""
    a, m = int(d.periodo[:4]), int(d.periodo[5:])
    fin = (date(a + (m == 12), m % 12 + 1, 1) - timedelta(days=1)).isoformat()
    hoy = date.today().isoformat()
    with transaccion(token) as conn:
        repo.exigir_permiso(conn)
        pools = [p for p in repo.pools(conn, d.periodo) if p['fijo'] > 0 or p['variable'] > 0]
        if not pools:
            raise ErrorNegocio(409, 'SIN_CIF', f'no hay CIF pendiente de repartir en {d.periodo}: llévelo primero desde Contabilidad')
        bases = repo.bases_minutos(conn, d.periodo)
        minutos = sum((b['minutos'] for b in bases), Decimal('0'))
        fecha = min(fin, hoy) if f'{d.periodo}-01' <= hoy else fin
        doc = repo.crear_documento(conn, fecha)
        resumen, plan = [], []
        for p in pools:
            tasa_fijo = (p['fijo'] / max(d.capacidad_minutos, minutos)) if p['fijo'] > 0 else Decimal('0')
            asignar = {'cif_variable': p['variable'] if minutos > 0 else Decimal('0'),
                       'cif_fijo': min(p['fijo'], (tasa_fijo * minutos).quantize(Decimal('0.01'))) if minutos > 0 else Decimal('0')}
            for comp in ('cif_variable', 'cif_fijo'):
                if asignar[comp] > 0:
                    plan.append(('distribuir', p['id'], comp, [{'objeto': b['id'], 'importe': str(v), 'base': str(b['minutos'])} for b, v in zip(bases, _reparto(asignar[comp], bases)) if v > 0]))
            resto = p['fijo'] + p['variable'] - asignar['cif_variable'] - asignar['cif_fijo']
            if resto > 0:
                plan.append(('baja', p['id'], None, resto))
            resumen.append({'centro': p['centro'], 'cif_variable': p['variable'], 'cif_fijo': p['fijo'], 'tasa_fijo_minuto': tasa_fijo.quantize(Decimal('0.000001')),
                            'asignado_variable': asignar['cif_variable'], 'asignado_fijo': asignar['cif_fijo'], 'no_absorbido': resto})

        def libro(evento: str) -> None:
            for n, (que, origen, comp, x) in enumerate(plan, 1):
                if que == 'distribuir':
                    repo.distribuir(conn, f'cif:{n}', doc, evento, d.periodo, origen, comp, x)
                else:
                    repo.baja(conn, f'cif:{n}', doc, evento, d.periodo, origen, x)
        # D-124: el asiento de destino del mes (CIF absorbido a 924101 y no absorbido a 925101 contra 791101) sale de este evento
        eventos.publicar(conn, 'costos.distribucion', doc, {'glosa': f'Distribución del CIF {d.periodo}'}, fecha, solo=('contabilidad',), preparar=libro)
        return {'periodo': d.periodo, 'capacidad_minutos': d.capacidad_minutos, 'minutos_reales': minutos, 'centros': resumen, **repo.resumen_cif(conn, d.periodo)}


@router.get('/cif')
def ver_cif(periodo: str = Query(pattern=r'^[0-9]{4}-(0[1-9]|1[0-2])$'), token: str = Depends(token_actual)):
    """CIF del periodo: acumulado, asignado y no absorbido por centro y componente; mano de obra y CIF por orden con sus minutos."""
    with transaccion(token) as conn:
        return {'periodo': periodo, **repo.resumen_cif(conn, periodo)}
