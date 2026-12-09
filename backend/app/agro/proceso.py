"""NEXIA Agroexportación A.4: orden de proceso (packing) y su costo (D-184).

La orden de proceso (OPA) toma producto de uno o varios lotes de recepción con un vale desde el kárdex (al costo promedio, cargado a su objeto
de costo) y deja la trazabilidad lote de recepción → orden de proceso. Los partes de producción dan cajas por presentación, calibre y
categoría, y descarte para el mercado nacional o desecho; la merma es lo que entra menos lo que sale. La mano de obra del packing, los
materiales de empaque, los servicios y los CIF llegan a su objeto de costo desde Planillas, Almacén, Compras y Costos. Al cerrar, Costos
devuelve el costo real: el descarte vendible entra al kárdex a su valor neto de realización y el resto del costo va a las cajas, por
presentación en proporción a sus kilos (NIC 2, párrafo 14). Costo por kilo exportable = costo de las cajas ÷ kilos en cajas."""
from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from typing import Literal

from fastapi import APIRouter, Depends, Path, Query
from pydantic import Field, model_validator

from app.agro import repositorio as repo_agro
from app.agro import repositorio_proceso as repo
from app.agro import repositorio_campo as repo_campo
from app.agro.router import UUID_RE, Estricto, _abrir, _existe, _producto
from app.comun.errores import ErrorNegocio
from app.comun.sesion import token_actual
from app.db import transaccion
from app.plataforma import eventos

router = APIRouter(prefix='/api/agro', tags=['agro'])
PRES = r'^[A-Za-z0-9-]{1,12}$'
CLASE = r'^[A-Za-z0-9+-]{1,10}$'
ALMACEN = r'^[A-Za-z0-9_-]{1,20}$'
KILOS = dict(gt=0, max_digits=12, decimal_places=3)
COMPONENTES = ('material', 'mano_obra', 'servicio', 'cif_variable', 'cif_fijo')
C2 = Decimal('0.01')


class Presentacion(Estricto):
    codigo: str = Field(pattern=PRES)
    nombre: str = Field(min_length=2, max_length=80)
    item_id: str = Field(pattern=UUID_RE)
    kilos_caja: Decimal = Field(gt=0, max_digits=10, decimal_places=3)


class Presentaciones(Estricto):
    presentaciones: list[Presentacion] = Field(max_length=100)

    @model_validator(mode='after')
    def sin_repetir(self):
        for p in self.presentaciones:
            p.codigo = p.codigo.upper()
        if len({p.codigo for p in self.presentaciones}) < len(self.presentaciones):
            raise ValueError('cada presentación va una sola vez')
        return self


class NuevoProceso(Estricto):
    fecha: date
    item_id: str = Field(pattern=UUID_RE)
    observacion: str | None = Field(default=None, min_length=2, max_length=200)


class Vale(Estricto):
    fecha: date
    recepcion_id: str = Field(pattern=UUID_RE)
    kilos: Decimal = Field(**KILOS)
    almacen: str = Field(pattern=ALMACEN)


class Cajas(Estricto):
    presentacion: str = Field(pattern=PRES)
    calibre: str | None = Field(default=None, pattern=CLASE)
    categoria: str | None = Field(default=None, pattern=CLASE)
    cajas: int = Field(ge=1, le=1_000_000)


class Descarte(Estricto):
    destino: Literal['nacional', 'desecho']
    kilos: Decimal = Field(**KILOS)


class Produccion(Estricto):
    fecha: date
    cajas: list[Cajas] = Field(default_factory=list, max_length=200)
    descarte: list[Descarte] = Field(default_factory=list, max_length=10)

    @model_validator(mode='after')
    def algo(self):
        for c in self.cajas:
            c.presentacion = c.presentacion.upper()
            c.calibre = c.calibre.upper() if c.calibre else None
            c.categoria = c.categoria.upper() if c.categoria else None
        if not self.cajas and not self.descarte:
            raise ValueError('el parte trae cajas o descarte')
        return self


class Cierre(Estricto):
    fecha: date
    almacen: str = Field(pattern=ALMACEN)                                    # donde entran las cajas y el descarte vendible
    descarte_item_id: str | None = Field(default=None, pattern=UUID_RE)
    valor_kilo_nacional: Decimal | None = Field(default=None, gt=0, max_digits=12, decimal_places=4)

    @model_validator(mode='after')
    def coherente(self):
        self.almacen = self.almacen.upper()
        if (self.descarte_item_id is None) != (self.valor_kilo_nacional is None):
            raise ValueError('el descarte vendible entra con su ítem y su valor neto de realización por kilo')
        return self


@router.get('/presentaciones')
def ver_presentaciones(token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        _abrir(conn, date.today().isoformat(), None)
        return repo.presentaciones(conn)


@router.put('/presentaciones')
def cambiar_presentaciones(d: Presentaciones, token: str = Depends(token_actual)):
    """Cajas o envases de venta: su producto terminado y los kilos por caja. Una presentación ya producida no se quita."""
    with transaccion(token) as conn:
        _abrir(conn, date.today().isoformat(), 'agro.maestro.administrar')
        its = repo.items(conn, [p.item_id for p in d.presentaciones])
        if faltan := sorted({p.item_id for p in d.presentaciones if p.item_id not in its}):
            raise ErrorNegocio(404, 'NO_EXISTE', f"ítem inexistente: {', '.join(faltan)}")
        if servicios := sorted({its[p.item_id]['codigo'] for p in d.presentaciones if its[p.item_id]['tipo'] == 'servicio'}):
            raise ErrorNegocio(422, 'DATOS', f"el ítem {', '.join(servicios)} es un servicio: la caja es un producto")
        if usadas := repo.presentaciones_en_uso(conn, [p.codigo for p in d.presentaciones]):
            raise ErrorNegocio(409, 'EN_USO', f"no se puede quitar {', '.join(usadas)}: ya tiene cajas producidas")
        repo.reemplazar_presentaciones(conn, [p.model_dump() for p in d.presentaciones])
        return repo.presentaciones(conn)


def _proceso(conn, i: str) -> dict:
    return _existe(repo.proceso(conn, i), 'orden de proceso')


def _abierta(p: dict, fecha: date, que: str) -> None:
    if p['estado'] != 'abierta':
        raise ErrorNegocio(409, 'ESTADO', f"la orden de proceso {p['registro']} está {p['estado']}")
    if fecha < date.fromisoformat(p['fecha']):
        raise ErrorNegocio(422, 'DATOS', f'{que} no puede ser anterior a la orden de proceso')


@router.post('/procesos', status_code=201)
def crear(d: NuevoProceso, token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        _abrir(conn, d.fecha.isoformat(), 'agro.recepcion.registrar')
        p = _producto(conn, d.item_id)
        return repo.proceso(conn, repo.crear(conn, {'fecha': d.fecha.isoformat(), 'item_id': d.item_id, 'observacion': d.observacion,
                                                    'producto': f"{p['codigo']} {p['descripcion']}"}))


@router.get('/procesos')
def listar(estado: Literal['abierta', 'cerrada', 'anulada'] | None = Query(default=None), token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        _abrir(conn, date.today().isoformat(), None)
        return repo.procesos(conn, estado)


@router.get('/procesos/{proceso_id}')
def ver(proceso_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        _abrir(conn, date.today().isoformat(), None)
        return _proceso(conn, proceso_id)


@router.post('/procesos/{proceso_id}/lotes', status_code=201)
def entrar_lote(d: Vale, proceso_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    """Vale de un lote de recepción al proceso: el kárdex descarga los kilos al costo promedio y los carga a la orden. Solo entra producto
    aceptado en la calidad de recepción, del mismo producto de la orden y hasta lo que queda del neto del lote."""
    with transaccion(token) as conn:
        fecha = d.fecha.isoformat()
        _abrir(conn, fecha, 'agro.recepcion.registrar')
        p = _proceso(conn, proceso_id)
        _abierta(p, d.fecha, 'el vale')
        r = _existe(repo_agro.recepcion(conn, d.recepcion_id), 'recepción')
        if r['item_id'] != p['item_id']:
            raise ErrorNegocio(422, 'DATOS', f"la recepción {r['registro']} es de {r['producto']} y la orden procesa {p['producto']}")
        if r['estado'] not in ('aceptado', 'aceptado_descuento'):
            raise ErrorNegocio(409, 'ESTADO', f"la recepción {r['registro']} está {r['estado'].replace('_', ' ')}: entra al proceso lo aceptado en calidad")
        if d.fecha < date.fromisoformat(r['fecha']):
            raise ErrorNegocio(422, 'DATOS', f"el vale no puede ser anterior a la recepción {r['registro']}")
        queda = r['neto'] - repo.procesado(conn, d.recepcion_id)
        if d.kilos > queda:
            raise ErrorNegocio(422, 'DATOS', f"de la recepción {r['registro']} quedan {queda} kg por procesar")
        if not eventos.habilitado(conn, 'almacenes', fecha):
            raise ErrorNegocio(409, 'MODULO', 'el producto entra al proceso desde el kárdex: la empresa no tiene contratado el módulo Almacenes')
        doc = repo.documento(conn, 'VFA', fecha)
        # D-200: la fruta propia sale del ítem con que entró su cosecha, a su propio costo promedio, no del de la fruta comprada
        cosechado = repo_campo.item_de_cosecha(conn, d.recepcion_id) if r['origen'] == 'propio' else None
        item = cosechado or p['item_id']
        # D-190: la fruta de cosecha propia sale de la 241101; la comprada, de la cuenta de existencia de su rubro (241102)
        _, res = eventos.publicar(conn, 'agro.consumo_propio' if r['origen'] == 'propio' else 'agro.consumo_producto', doc, {
            'kardex': [{'linea': 1, 'tipo': 'consumo', 'item_id': item, 'almacen': d.almacen.upper(), 'cantidad': str(d.kilos), 'objeto_id': p['objeto_id'],
                        **({'lote': r['registro']} if cosechado else {})}],           # la cosecha entró como lote de su ticket
            'glosa': f"Lote {r['registro']} a la orden de proceso {p['registro']}"[:200]}, fecha)
        costo = sum((m['costo_total'] for m in res['almacenes']['movimientos']), Decimal('0.00'))
        repo.consumir(conn, doc, proceso_id, {'recepcion_id': d.recepcion_id, 'fecha': fecha, 'almacen': d.almacen.upper(), 'kilos': d.kilos, 'costo': costo})
        return _proceso(conn, proceso_id)


@router.post('/procesos/{proceso_id}/produccion', status_code=201)
def producir(d: Produccion, proceso_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    """Parte de producción: cajas por presentación, calibre y categoría, y descarte. No sale más de lo que entró al proceso."""
    with transaccion(token) as conn:
        _abrir(conn, d.fecha.isoformat(), 'agro.recepcion.registrar')
        p = _proceso(conn, proceso_id)
        _abierta(p, d.fecha, 'el parte')
        pres = {x['codigo']: x for x in repo.presentaciones(conn)}
        if faltan := sorted({c.presentacion for c in d.cajas if c.presentacion not in pres}):
            raise ErrorNegocio(422, 'DATOS', f"presentación inexistente: {', '.join(faltan)}")
        f = repo_agro.ficha(conn, p['item_id'])
        clases = {('calibre', x['codigo']) for x in f['calibres']} | {('categoria', x['codigo']) for x in f['categorias']}
        for c in d.cajas:
            for tipo, v in (('calibre', c.calibre), ('categoria', c.categoria)):
                if v and (tipo, v) not in clases:
                    raise ErrorNegocio(422, 'DATOS', f"{'el calibre' if tipo == 'calibre' else 'la categoría'} {v} no está en la ficha de {p['producto']}")
        cajas = [{**c.model_dump(), 'kilos': c.cajas * pres[c.presentacion]['kilos_caja']} for c in d.cajas]
        sale = sum((c['kilos'] for c in cajas), Decimal('0')) + sum((x.kilos for x in d.descarte), Decimal('0'))
        disponible = p['kilos_entrada'] - p['kilos_cajas'] - p['kilos_descarte']
        if sale > disponible:
            raise ErrorNegocio(422, 'DATOS', f"en el proceso quedan {disponible} kg sin salir y el parte saca {sale:f}")
        repo.producir(conn, proceso_id, d.fecha.isoformat(), cajas, [x.model_dump() for x in d.descarte])
        return _proceso(conn, proceso_id)


def repartir(total: Decimal, partes: list[tuple[str, Decimal]]) -> dict[str, Decimal]:
    """Reparte el total en proporción a los kilos; la última parte se lleva el redondeo."""
    peso = sum((k for _, k in partes), Decimal('0'))
    salida, acumulado = {}, Decimal('0.00')
    for n, (clave, kilos) in enumerate(partes):
        v = total - acumulado if n == len(partes) - 1 else (total * kilos / peso).quantize(C2, ROUND_HALF_UP)
        salida[clave] = v
        acumulado += v
    return salida


@router.post('/procesos/{proceso_id}/cierre', status_code=201)
def cerrar(d: Cierre, proceso_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    """Cierre con el costo real de Costos: el descarte vendible entra al kárdex a su valor neto de realización y el resto del costo entra con
    las cajas, por presentación en proporción a sus kilos (NIC 2, párrafo 14). El desecho no tiene valor; la merma queda en el costo."""
    with transaccion(token) as conn:
        fecha = d.fecha.isoformat()
        _abrir(conn, fecha, 'agro.recepcion.registrar')
        p = _proceso(conn, proceso_id)
        _abierta(p, d.fecha, 'el cierre')
        if not p['kilos_cajas']:
            raise ErrorNegocio(409, 'PENDIENTE', f"la orden de proceso {p['registro']} no tiene cajas producidas")
        nacional = sum((x['kilos'] for x in p['descarte'] if x['destino'] == 'nacional'), Decimal('0'))
        desecho = sum((x['kilos'] for x in p['descarte'] if x['destino'] == 'desecho'), Decimal('0'))
        if nacional and d.descarte_item_id is None:
            raise ErrorNegocio(422, 'DATOS', f"hay {nacional:f} kg de descarte para el mercado nacional: indique su ítem y su valor neto de realización por kilo")
        if not nacional and d.descarte_item_id:
            raise ErrorNegocio(422, 'DATOS', 'la orden no tiene descarte para el mercado nacional')
        for m in ('costos', 'almacenes'):
            if not eventos.habilitado(conn, m, fecha):
                raise ErrorNegocio(409, 'MODULO', f"la orden se cierra con su costo real y entra al kárdex: la empresa no tiene contratado el módulo {m.capitalize()}")
        pres = {x['codigo']: x for x in repo.presentaciones(conn)}
        ids = sorted({pres[c['presentacion']]['item_id'] for c in p['cajas']} | ({d.descarte_item_id} if d.descarte_item_id else set()))
        its = repo.items(conn, ids)
        if d.descarte_item_id and d.descarte_item_id not in its:
            raise ErrorNegocio(404, 'NO_EXISTE', 'ítem de descarte inexistente')
        if no := sorted({its[i]['codigo'] for i in ids if not its[i]['afecta_almacen']}):
            raise ErrorNegocio(422, 'DATOS', f"el ítem {', '.join(no)} no está en un rubro que afecte al almacén")
        doc = repo.documento(conn, 'CPA', fecha)
        _, r = eventos.publicar(conn, 'agro.cierre_proceso', doc, {'cierre': {'objeto_id': p['objeto_id']}, 'glosa': f"Cierre de la orden de proceso {p['registro']}"},
                                fecha, solo=('costos',))
        costo = {c: Decimal(str(r['costos']['costo'].get(c, '0.00'))) for c in COMPONENTES}
        total = sum(costo.values(), Decimal('0.00'))
        vnr = (nacional * d.valor_kilo_nacional).quantize(C2, ROUND_HALF_UP) if nacional else Decimal('0.00')
        if vnr > total:
            raise ErrorNegocio(422, 'DATOS', f"el descarte vendible ({vnr}) vale más que el costo de la orden ({total})")
        por_item: dict[str, dict] = {}
        for c in p['cajas']:
            x = por_item.setdefault(pres[c['presentacion']]['item_id'], {'cajas': 0, 'kilos': Decimal('0')})
            x['cajas'] += c['cajas']
            x['kilos'] += c['kilos']
        costo_cajas = total - vnr
        reparto = repartir(costo_cajas, [(i, x['kilos']) for i, x in por_item.items()])
        kardex = [{'linea': n, 'tipo': 'ingreso', 'item_id': i, 'almacen': d.almacen, 'cantidad': str(x['cajas']), 'objeto_id': p['objeto_id'], 'lote': p['registro'],
                   'costo': str(reparto[i])} for n, (i, x) in enumerate(por_item.items(), 1)]
        eventos.publicar(conn, 'agro.ingreso_cajas', doc, {'kardex': kardex, 'glosa': f"Cajas de la orden de proceso {p['registro']}"}, fecha, solo=('almacenes', 'contabilidad'))
        if vnr:
            eventos.publicar(conn, 'agro.ingreso_descarte', doc, {
                'kardex': [{'linea': len(kardex) + 1, 'tipo': 'ingreso', 'item_id': d.descarte_item_id, 'almacen': d.almacen, 'cantidad': str(nacional),
                            'objeto_id': p['objeto_id'], 'lote': p['registro'], 'costo': str(vnr)}],
                'glosa': f"Descarte vendible de la orden de proceso {p['registro']} a valor neto de realización"}, fecha, solo=('almacenes', 'contabilidad'))
        repo.cerrar(conn, proceso_id, {'documento_id': doc, 'fecha': fecha, 'kilos_entrada': p['kilos_entrada'], 'kilos_cajas': p['kilos_cajas'],
                                       'kilos_nacional': nacional, 'kilos_desecho': desecho, 'merma': p['kilos_entrada'] - p['kilos_cajas'] - p['kilos_descarte'],
                                       **costo, 'valor_kilo_nacional': d.valor_kilo_nacional, 'costo_descarte': vnr, 'costo_cajas': costo_cajas,
                                       'almacen': d.almacen, 'descarte_item_id': d.descarte_item_id if vnr else None})
        return _proceso(conn, proceso_id)
