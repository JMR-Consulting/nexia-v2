"""NEXIA Manufactura: la OP desde el pedido de Comercial (D-167).

Cuando Comercial manda a producir un estilo de su pedido, Manufactura lo recibe como requerimiento (consumidor.py). Desde el requerimiento se
abre la OP: la cantidad, la entrega y la distribución por color y talla salen del pedido; el producto, la ruta y la receta los pone Manufactura.
Comercial se entera por evento de la OP abierta y, a medida que Acabado empaca, de las prendas y las cajas listas para el packing list (D-170)."""
from datetime import date

from fastapi import APIRouter, Depends, Path, Query
from pydantic import Field

from app.comun.errores import ErrorNegocio
from app.comun.sesion import token_actual
from app.db import transaccion
from app.manufactura import repositorio as repo_op
from app.manufactura import repositorio_acabado as repo_acabado
from app.manufactura import repositorio_pedidos as repo
from app.manufactura.router import UUID_RE, Estricto, Material, NuevaOP, PasoRuta, _abrir, crear
from app.plataforma import eventos

router = APIRouter(prefix='/api/manufactura', tags=['manufactura'])


class DesdePedido(Estricto):
    fecha: date
    item_id: str = Field(pattern=UUID_RE)
    ruta: list[PasoRuta] | None = Field(default=None, min_length=1, max_length=20)
    materiales: list[Material] = Field(default_factory=list, max_length=100)


def avisar(conn, op_id: str, fecha: str) -> None:
    """Informa a Comercial la OP del estilo de su pedido y las prendas empacadas, listas para el embarque."""
    r = repo.de_op(conn, op_id)
    if r is None:
        return
    a = repo_acabado.acabado(conn, op_id)
    cajas = [{k: str(c[k]) if k in ('peso_neto', 'peso_bruto', 'largo', 'ancho', 'alto') else c[k]
              for k in ('desde', 'hasta', 'color', 'talla', 'prendas_caja', 'peso_neto', 'peso_bruto', 'largo', 'ancho', 'alto')} for c in a['cajas']]
    eventos.publicar(conn, 'manufactura.pedido', op_id, {'pedido': {'pedido_id': r['pedido_id'], 'estilo': r['estilo'], 'orden': r['op'],
                                                                    'despachadas': a['totales']['empacado'] or None, 'cajas': cajas}}, fecha, solo=('comercial',))


@router.get('/requerimientos')
def listar(pendientes: bool = Query(default=False), token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        _abrir(conn, date.today().isoformat(), permiso=False)
        return repo.requerimientos(conn, pendientes)


@router.post('/requerimientos/{requerimiento_id}/op', status_code=201)
def abrir_op(d: DesdePedido, requerimiento_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    """Abre la OP del estilo del pedido con su cantidad, entrega y distribución por color y talla."""
    with transaccion(token) as conn:
        fecha = d.fecha.isoformat()
        _abrir(conn, fecha)
        r = repo.requerimiento(conn, requerimiento_id)
        if r is None:
            raise ErrorNegocio(404, 'NO_EXISTE', 'requerimiento inexistente')
        if r['op']:
            raise ErrorNegocio(409, 'ESTADO', f"el estilo {r['estilo']} del pedido {r['pedido']} ya tiene la OP {r['op']}")
        if d.fecha > date.fromisoformat(r['entrega']):
            raise ErrorNegocio(422, 'DATOS', f"la OP no puede abrirse después de la entrega pedida ({r['entrega']})")
        op_id = crear(conn, NuevaOP(fecha=d.fecha, entrega=date.fromisoformat(r['entrega']), item_id=d.item_id, cantidad=sum(x['cantidad'] for x in r['lineas']),
                                    pedido=(r['po'] or r['pedido'])[:40], ruta=d.ruta, materiales=d.materiales))
        repo_acabado.reemplazar_tallas(conn, op_id, [{'color': x['color'].upper(), 'talla': x['talla'].upper(), 'cantidad': x['cantidad']} for x in r['lineas']])
        repo.vincular(conn, requerimiento_id, op_id)
        avisar(conn, op_id, fecha)
        return repo_op.op(conn, op_id)
