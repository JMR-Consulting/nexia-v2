"""Compras (D-103, D-234): registro de comprobantes recibidos con su asiento automático (D-100, D-102). Con el módulo completo, la factura
se liga a la orden de compra y a lo recibido (D-235)."""
from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from typing import Literal

from fastapi import APIRouter, Depends, Path, Query
from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.compras import calculo
from app.compras import repositorio as repo
from app.compras import repositorio_ordenes as repo_ordenes
from app.comun.errores import ErrorNegocio
from app.comun.sesion import token_actual
from app.db import transaccion
from app.nucleo import sire_conciliacion as conciliacion
from app.nucleo.repositorio import avisos_tercero
from app.plataforma import eventos

router = APIRouter(prefix='/api/compras', tags=['compras'])
UUID_RE = r'^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$'
PERIODO_RE = r'^[0-9]{4}-(0[1-9]|1[0-2])$'
IMPORTE = Field(ge=0, max_digits=16, decimal_places=2)
DEVOLUCION = ('01', '06', '07')
TIPOS = {'01': 'FC', '02': 'RH', '03': 'BC', '07': 'NCC', '08': 'NDC'}
EVENTOS = {'01': 'compras.factura', '02': 'compras.honorarios', '03': 'compras.boleta', '07': 'compras.nota_credito', '08': 'compras.nota_debito'}


class Estricto(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)


class Linea(Estricto):
    item_id: str = Field(pattern=UUID_RE)
    descripcion: str | None = Field(default=None, min_length=1, max_length=250)
    cantidad: Decimal = Field(gt=0, max_digits=20, decimal_places=6)
    afectacion: Literal['10', '20', '30'] = '10'
    base: Decimal = IMPORTE
    centro_costo: str | None = Field(default=None, pattern=r'^[A-Z0-9_]{1,12}$')
    almacen: str | None = Field(default=None, pattern=r'^[A-Z0-9_-]{1,20}$')
    objeto_id: str | None = Field(default=None, pattern=UUID_RE)
    orden_linea: int | None = Field(default=None, ge=1, le=9999)          # D-235: línea de la orden de compra que factura


class CompraNueva(Estricto):
    tipo: Literal['01', '02', '03', '07', '08']
    proveedor_id: str = Field(pattern=UUID_RE)
    serie: str = Field(pattern=r'^[A-Z0-9]{1,4}$')
    numero: str = Field(pattern=r'^[0-9]{1,10}$')
    fecha_emision: date
    fecha_vencimiento: date | None = None
    fecha_contable: date | None = None
    moneda: Literal['PEN', 'USD'] = 'PEN'
    tipo_cambio: Decimal | None = Field(default=None, gt=0, max_digits=12, decimal_places=6)
    lineas: list[Linea] = Field(min_length=1, max_length=200)
    detraccion_codigo: str | None = Field(default=None, pattern=r'^[0-9]{3}$')
    percepcion: Decimal | None = Field(default=None, gt=0, max_digits=16, decimal_places=2)
    suspension_cuarta: bool = False
    referencia_id: str | None = Field(default=None, pattern=UUID_RE)
    motivo: str | None = Field(default=None, pattern=r'^[0-9]{2}$')
    orden_id: str | None = Field(default=None, pattern=UUID_RE)
    # D-271: el proveedor es MYPE de restaurante, hotel o alojamiento y facturó con la tasa especial del IGV (Ley 31556)
    igv_tasa_especial: bool = False
    borrador: bool = False

    @model_validator(mode='after')
    def coherente(self):
        if (self.moneda == 'USD') != (self.tipo_cambio is not None):
            raise ValueError('el tipo de cambio va solo, y siempre, con moneda USD')
        if self.igv_tasa_especial and self.tipo not in ('01', '03'):
            raise ValueError('la tasa especial del IGV va en una factura o boleta; la nota usa la del comprobante que modifica')
        if self.tipo in ('07', '08') and not (self.referencia_id and self.motivo):
            raise ValueError('la nota de crédito o débito exige referencia_id y motivo')
        if self.tipo not in ('07', '08') and (self.referencia_id or self.motivo):
            raise ValueError('referencia_id y motivo son solo para notas de crédito o débito')
        if self.percepcion and self.tipo != '01':
            raise ValueError('la percepción solo va en una factura')
        if self.suspension_cuarta and self.tipo != '02':
            raise ValueError('la suspensión de cuarta categoría solo va en un recibo por honorarios')
        if self.fecha_vencimiento and self.fecha_vencimiento < self.fecha_emision:
            raise ValueError('el vencimiento no puede ser anterior a la emisión')
        if self.orden_id and self.tipo != '01':
            raise ValueError('la orden de compra se liga a una factura')
        if any(x.orden_linea for x in self.lineas) != bool(self.orden_id):
            raise ValueError('orden_id y orden_linea van juntos: la factura de la orden liga al menos una línea')
        return self


def _confirmar(conn, documento_id: str, tipo: str) -> dict:
    """Confirma con la numeración interna, publica el evento y deja que Contabilidad (si está habilitada) genere el asiento."""
    c = repo.compra(conn, documento_id)
    repo.confirmar(conn, documento_id, TIPOS[tipo])
    lineas = repo.lineas_para_evento(conn, documento_id)
    tc = Decimal(c['tipo_cambio'] or 1)
    kardex = [{'linea': x['linea'], 'tipo': 'ingreso', 'item_id': x['item_id'], 'ubicacion_id': x['ubicacion_id'], 'cantidad': str(x['cantidad']),
               'costo': str(calculo.redondear((x['base'] + (x['igv'] if tipo == '03' else 0)) * tc))} for x in lineas if x['ubicacion_id']]
    # D-111: la nota de crédito por devolución (catálogo 09: 01 anulación, 06 total, 07 por ítem) mueve el almacén al mismo costo
    # con que el bien entró (compra) o salió (venta); el almacén es el del comprobante que modifica
    if tipo == '07' and c['motivo'] in DEVOLUCION and eventos.habilitado(conn, 'almacenes', c['fecha_contable']):
        kardex += [{'linea': x['linea'], 'tipo': 'devolucion_compra', 'item_id': x['item_id'], 'cantidad': str(x['cantidad']), 'referencia_id': c['referencia_id']}
                   for x in lineas if x['afecta_almacen']]
    # D-237: la diferencia de precio contra la orden ajusta el valor del inventario (NIC 2 párr. 10-11; LIR art. 20); lo recibido se
    # cancela de la 421101 a su valor en libros (NIC 21 párr. 23 y 28; LIR art. 61)
    ligada = next((x['orden_id'] for x in lineas if x['recibido'] is not None), None)
    if ligada and eventos.habilitado(conn, 'almacenes', c['fecha_contable']):
        oc, docs = repo_ordenes.orden(conn, ligada), repo_ordenes.recepciones_ids(conn, ligada)
        kardex += [{'linea': x['linea'], 'tipo': 'precio', 'item_id': x['item_id'], 'almacen': oc['almacen'], 'cantidad': str(x['cantidad']),
                    'importe': str(calculo.redondear((x['base'] - x['recibido']) * tc)), 'documentos': docs}
                   for x in lineas if x['recibido'] is not None and x['base'] != x['recibido']]
    # D-239 (P-110): la nota de crédito por descuento o rebaja (no devolución) de un bien reduce su costo de adquisición (NIC 2 párr. 11;
    # LIR art. 20): rebaja el valor de lo que sigue en el almacén donde entró y el costo de ventas de lo que ya salió, como D-237
    if tipo == '07' and c['motivo'] not in DEVOLUCION and eventos.habilitado(conn, 'almacenes', c['fecha_contable']):
        origen = {}
        for o in repo.lineas_para_evento(conn, c['referencia_id']):
            if o['afecta_almacen'] and o['item_id'] not in origen:
                if o['orden_id']:
                    origen[o['item_id']] = {'almacen': repo_ordenes.orden(conn, o['orden_id'])['almacen'], 'documentos': repo_ordenes.recepciones_ids(conn, o['orden_id'])}
                elif o['ubicacion_id']:
                    origen[o['item_id']] = {'ubicacion_id': o['ubicacion_id'], 'documentos': [c['referencia_id']]}
        for x in lineas:
            if x['afecta_almacen'] and x['item_id'] in origen:
                x['ajuste_kardex'] = True
                kardex.append({'linea': x['linea'], 'tipo': 'precio', 'item_id': x['item_id'], **origen[x['item_id']], 'cantidad': str(x['cantidad']),
                               'importe': str(-calculo.redondear(x['base'] * tc))})
    costos = [{'linea': x['linea'], 'objeto_id': x['objeto_costo_id'], 'fuente': 'compra', 'componente': 'material' if x['afecta_almacen'] else 'servicio',
               'cantidad': str(x['cantidad']),                                    # D-135: Confección controla las prendas facturadas por el taller
               'importe': str(calculo.redondear((x['base'] + (x['igv'] if tipo == '03' else 0)) * tc)),
               'original': str(calculo.redondear(x['base'] + (x['igv'] if tipo == '03' else 0)))}   # D-181: Manufactura controla la factura del taller en su moneda
              for x in lineas if x['objeto_costo_id'] and tipo in ('01', '02', '03')]
    datos = {**calculo.datos_evento(tipo, c, lineas), **({'kardex': kardex} if kardex else {}), **({'documento_cancelado': ligada} if ligada else {}), **({'costos': costos} if costos else {}), 'glosa': f"{c['tipo_nombre']} {c['serie']}-{c['numero']} · {c['proveedor_nombre']}"[:200],
             # D-127: lo que Tesorería necesita para la cartera por pagar; del recibo por honorarios se paga el neto de la retención
             'cartera': {'lado': 'pagar', 'tercero_id': c['proveedor_id'], 'comprobante': f"{c['serie']}-{c['numero']}", 'fecha': c['fecha_emision'],
                         'vencimiento': c['fecha_vencimiento'], 'moneda': c['moneda'], 'total': format(c['total'] - (c['retencion_cuarta'] or 0), 'f'),
                         'signo': -1 if tipo == '07' else 1, 'honorarios': tipo == '02',
                         'detraccion': format(c['detraccion_importe'], 'f') if c['detraccion_importe'] else None, 'referencia_id': c['referencia_id']}}
    evento = ('compras.factura_orden' if any(x['recibido'] is not None for x in lineas)                     # D-235
              else 'compras.nota_credito_precio' if any(x.get('ajuste_kardex') for x in lineas) else EVENTOS[tipo])   # D-239
    _, resultado = eventos.publicar(conn, evento, documento_id, datos, c['fecha_contable'])
    asiento = resultado.get('contabilidad', {}).get('asiento_id') if 'contabilidad' in resultado else None
    if 'contabilidad' in resultado and asiento is None:
        raise ErrorNegocio(409, 'SIN_ASIENTO', 'la compra no genera asiento con la plantilla vigente')
    return {**repo.compra(conn, documento_id), 'asiento_id': asiento, 'avisos': avisos_tercero(conn, c['proveedor_id'])}


@router.post('', status_code=201)
def registrar(d: CompraNueva, token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        return _registrar(conn, d, repo.origen_pantalla(conn))


def _registrar(conn, d: CompraNueva, origen: str) -> dict:
    repo.exigir_permiso(conn)                                  # también un borrador exige el permiso de registrar compras
    fecha = d.fecha_emision.isoformat()
    if repo.proveedor(conn, d.proveedor_id) is None:
        raise ErrorNegocio(404, 'NO_EXISTE', 'proveedor inexistente')
    items = repo.items(conn, list({x.item_id for x in d.lineas}))
    faltan = sorted({x.item_id for x in d.lineas} - set(items))
    if faltan:
        raise ErrorNegocio(404, 'NO_EXISTE', f'ítem inexistente: {faltan[0]}')
    cc = repo.centros(conn, sorted({x.centro_costo for x in d.lineas if x.centro_costo}))
    sin_cc = sorted({x.centro_costo for x in d.lineas if x.centro_costo} - set(cc))
    if sin_cc:
        raise ErrorNegocio(404, 'NO_EXISTE', f'centro de costo inexistente: {sin_cc[0]}')
    _, ligadas, avisos = _contra_orden(conn, d, items) if d.orden_id else (None, {}, [])
    ub = {}
    con_almacen = eventos.habilitado(conn, 'almacenes', (d.fecha_contable or d.fecha_emision).isoformat())
    pedidos = sorted({x.almacen for x in d.lineas if x.almacen})
    if pedidos and not con_almacen:
        raise ErrorNegocio(422, 'DATOS', 'el módulo Almacenes no está activo: la línea no lleva almacén')
    if con_almacen and d.tipo in ('01', '03'):
        sin = [x for x in d.lineas if items[x.item_id]['afecta_almacen'] and not x.almacen and not x.orden_linea]   # lo recibido ya entró
        if sin:
            raise ErrorNegocio(422, 'DATOS', f'indique el almacén de la línea {d.lineas.index(sin[0]) + 1}: es un bien que ingresa al kárdex')
        ub = repo.ubicaciones(conn, pedidos)
        if set(pedidos) - set(ub):
            raise ErrorNegocio(404, 'NO_EXISTE', f'almacén inexistente: {sorted(set(pedidos) - set(ub))[0]}')
    objetos = sorted({x.objeto_id for x in d.lineas if x.objeto_id})
    if objetos:
        abiertos = repo.objetos_abiertos(conn, objetos)
        if set(objetos) - abiertos:
            raise ErrorNegocio(422, 'DATOS', 'la orden o proyecto de costo no existe o está cerrado')
        if any(x.objeto_id and x.almacen for x in d.lineas):
            raise ErrorNegocio(422, 'DATOS', 'el bien que ingresa al almacén se imputa a la orden con el vale de salida, no en la compra')
    tasa_igv = _tasa_igv(conn, d, fecha)
    lineas = [{'item_id': x.item_id, 'descripcion': x.descripcion or items[x.item_id]['descripcion'], 'cantidad': x.cantidad,
               'afectacion': x.afectacion, 'base': x.base, 'centro_costo_id': cc[x.centro_costo]['id'] if x.centro_costo else None,
               'ubicacion_id': ub.get(x.almacen), 'objeto_costo_id': x.objeto_id, 'orden_id': d.orden_id if x.orden_linea else None,
               'orden_linea': x.orden_linea, 'recibido': ligadas[x.orden_linea]['recibido'] if x.orden_linea else None}
              for x in d.lineas]
    tot = calculo.totales(d.tipo, lineas, tasa_igv)
    if tot['total'] <= 0:
        raise ErrorNegocio(422, 'DATOS', 'el comprobante debe tener un total mayor que cero')
    cab = {'proveedor_id': d.proveedor_id, 'tipo': d.tipo, 'serie': d.serie, 'numero': d.numero.lstrip('0') or '0', 'fecha_emision': fecha,
           'fecha_vencimiento': d.fecha_vencimiento.isoformat() if d.fecha_vencimiento else None,
           'fecha_contable': (d.fecha_contable or d.fecha_emision).isoformat(), 'moneda': d.moneda, 'tipo_cambio': d.tipo_cambio,
           **tot, 'detraccion_codigo': None, 'detraccion_importe': None, 'percepcion_importe': d.percepcion, 'retencion_cuarta': None,
           'referencia_id': d.referencia_id, 'motivo': d.motivo, 'origen': origen, 'tasa_igv': tasa_igv}
    if d.detraccion_codigo:
        t = repo.tasa(conn, 'detraccion', d.detraccion_codigo, fecha)
        if t is None:
            raise ErrorNegocio(422, 'DATOS', f'el código de detracción {d.detraccion_codigo} no existe o no está vigente')
        importe = calculo.detraccion(tot['total'] * (d.tipo_cambio or 1), t['tasa'], t['monto_minimo'])
        if importe is None:
            raise ErrorNegocio(422, 'DATOS', f'la operación no supera S/ {t["monto_minimo"]}: no corresponde detracción')
        cab['detraccion_codigo'], cab['detraccion_importe'] = d.detraccion_codigo, importe
    if d.tipo == '02':
        t = repo.tasa(conn, 'retencion_cuarta', 'general', fecha)
        cab['retencion_cuarta'] = calculo.retencion_cuarta(tot['total'], t['tasa'], t['monto_minimo'], d.suspension_cuarta)
    if d.tipo in ('07', '08'):
        if not repo.catalogo(conn, 'cat09' if d.tipo == '07' else 'cat10', d.motivo):
            raise ErrorNegocio(422, 'DATOS', f'motivo {d.motivo} inexistente en el catálogo SUNAT')
        ref = repo.referencia(conn, d.referencia_id)
        if ref is None:
            raise ErrorNegocio(404, 'NO_EXISTE', 'comprobante de referencia inexistente')
        if ref['proveedor_id'] != d.proveedor_id or ref['estado'] != 'confirmado' or ref['tipo_comprobante'] not in ('01', '03'):
            raise ErrorNegocio(422, 'DATOS', 'la referencia debe ser una factura o boleta confirmada del mismo proveedor')
        if d.tipo == '07' and tot['total'] > ref['total']:
            raise ErrorNegocio(422, 'DATOS', 'la nota de crédito no puede superar el total del comprobante que modifica')
        if d.tipo == '07' and d.motivo in DEVOLUCION and repo.recibida_con_orden(conn, d.referencia_id):
            raise ErrorNegocio(422, 'DATOS', 'la factura liquidó bienes recibidos con orden de compra: la devolución sale del almacén con su vale '
                                             'y la nota de crédito va por descuento')
    documento_id = repo.crear(conn, TIPOS[d.tipo], cab, lineas)
    if d.borrador:
        return {**repo.compra(conn, documento_id), 'asiento_id': None, 'avisos': avisos_tercero(conn, d.proveedor_id) + avisos}
    r = _confirmar(conn, documento_id, d.tipo)
    return {**r, 'avisos': r['avisos'] + avisos}


def _contra_orden(conn, d: CompraNueva, items: dict) -> tuple[dict, dict, list[str]]:
    """D-235: control de tres vías. Los bienes se facturan hasta lo recibido y aún no facturado; los servicios, hasta lo pedido. Lo
    recibido sale de la 421101 al valor con que entró (en la moneda de la orden); la diferencia de precio ajusta el costo del inventario
    por lo que sigue en el almacén y el costo de ventas por lo que ya salió (D-237)."""
    o = repo_ordenes.orden(conn, d.orden_id)
    if o is None:
        raise ErrorNegocio(404, 'NO_EXISTE', 'orden de compra inexistente')
    if o['estado'] == 'anulada':
        raise ErrorNegocio(409, 'ESTADO', 'la orden de compra está anulada')
    if o['proveedor_id'] != d.proveedor_id or o['moneda'] != d.moneda:
        raise ErrorNegocio(422, 'DATOS', 'la factura debe ser del proveedor y en la moneda de la orden de compra')
    if len({x.orden_linea for x in d.lineas if x.orden_linea}) != len([x for x in d.lineas if x.orden_linea]):
        raise ErrorNegocio(422, 'DATOS', 'cada línea de la orden va una sola vez en la factura')
    ls = {x['linea']: x for x in o['lineas']}
    ligadas, avisos = {}, []
    for n, x in enumerate(d.lineas, 1):
        if not x.orden_linea:
            continue
        ol = ls.get(x.orden_linea)
        if ol is None:
            raise ErrorNegocio(404, 'NO_EXISTE', f'la orden no tiene la línea {x.orden_linea}')
        if ol['item_id'] != x.item_id:
            raise ErrorNegocio(422, 'DATOS', f'la línea {n} factura otro ítem que la línea {x.orden_linea} de la orden')
        if ol['afecta_almacen']:
            if x.almacen:
                raise ErrorNegocio(422, 'DATOS', f'la línea {n} ya entró al almacén con la recepción: no lleva almacén')
            disponible = ol['recibido'] - ol['facturado']
            if x.cantidad > disponible:
                raise ErrorNegocio(422, 'DATOS', f'la línea {n} factura {x.cantidad.normalize():f} y la orden tiene {disponible.normalize():f} recibidas por facturar')
            # la última factura de lo recibido se lleva el saldo exacto de la 421101 de esa línea
            recibido = (ol['valor_recibido'] - ol['valor_facturado'] if x.cantidad == disponible
                        else (ol['valor_recibido'] / ol['recibido'] * x.cantidad).quantize(Decimal('0.01'), ROUND_HALF_UP))
        else:
            if o['estado'] == 'cerrada':
                raise ErrorNegocio(409, 'ESTADO', 'la orden de compra está cerrada: el servicio pendiente ya no se factura')
            disponible = ol['cantidad'] - ol['facturado']
            if x.cantidad > disponible:
                raise ErrorNegocio(422, 'DATOS', f'la línea {n} factura {x.cantidad.normalize():f} y la orden tiene {disponible.normalize():f} por facturar')
            recibido = None
        pactado = (x.cantidad * ol['precio']).quantize(Decimal('0.01'), ROUND_HALF_UP)
        if abs(x.base - pactado) > Decimal('0.01'):
            avisos.append(f"la línea {n} vale {x.base:f} y a precio de la orden {pactado:f}: la diferencia "
                          + ("ajusta el costo del inventario recibido" if ol['afecta_almacen'] else "va a la cuenta del servicio"))
        ligadas[x.orden_linea] = {'recibido': recibido}
    return o, ligadas, avisos


@router.post('/{compra_id}/confirmar')
def confirmar(compra_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        c = repo.compra(conn, compra_id)
        if c is None:
            raise ErrorNegocio(404, 'NO_EXISTE', 'compra inexistente')
        if c['estado'] != 'borrador':
            raise ErrorNegocio(409, 'ESTADO', f'la compra está {c["estado"]}: solo se confirma un borrador')
        return _confirmar(conn, compra_id, c['tipo'])


@router.get('/catalogos')
def catalogos(fecha: date | None = None, token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        return repo.catalogos(conn, (fecha or date.today()).isoformat())


@router.get('')
def listar(periodo: str = Query(pattern=PERIODO_RE), token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        return repo.compras(conn, periodo)


@router.get('/{compra_id}')
def detalle(compra_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        c = repo.compra(conn, compra_id)
        if c is None:
            raise ErrorNegocio(404, 'NO_EXISTE', 'compra inexistente')
        return {**c, 'avisos': avisos_tercero(conn, c['proveedor_id'])}


# ---- SIRE: conciliación y bandeja de revisión (D-104) ----
class Sugerido(Estricto):
    item_id: str | None = Field(default=None, pattern=UUID_RE)
    centro_costo: str | None = Field(default=None, pattern=r'^[A-Z0-9_]{1,12}$')


@router.get('/sire/conciliacion')
def conciliar(periodo: str = Query(pattern=PERIODO_RE), token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        sire = repo.sire_compras(conn, periodo)
        nexia = repo.compras_para_conciliar(conn, periodo, [conciliacion.llave(s) for s in sire])
        filas_ = conciliacion.conciliar(sire, nexia)
    resumen = {e: sum(1 for f in filas_ if f['estado'] == e) for e in ('conciliado', 'diferencia', 'falta_en_nexia', 'falta_en_sire')}
    return {'periodo': periodo, 'resumen': resumen, 'comprobantes': filas_}


@router.post('/sire/{sire_id}/borrador', status_code=201)
def borrador_desde_sire(d: Sugerido, sire_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    """Crea en borrador la compra que está en SIRE y falta en NEX.IA, con el ítem y el centro de costo indicados o los
    del último comprobante del mismo proveedor. No genera asiento: el contador revisa y confirma (D-104)."""
    with transaccion(token) as conn:
        repo.exigir_permiso(conn)
        s = repo.sire_compra(conn, sire_id)
        if s is None:
            raise ErrorNegocio(404, 'NO_EXISTE', 'comprobante SIRE inexistente')
        if s['tipo_comprobante'] not in ('01', '02', '03'):
            raise ErrorNegocio(422, 'DATOS', 'las notas de crédito y débito e importaciones se registran desde «Registrar compra»')
        if s['otros']:
            raise ErrorNegocio(422, 'DATOS', 'el comprobante tiene ISC u otros tributos: regístrelo desde «Registrar compra»')
        if repo.compras_para_conciliar(conn, '0000-00', [conciliacion.llave(s)]):
            raise ErrorNegocio(409, 'EXISTE', 'el comprobante ya está registrado en NEX.IA')
        proveedor = repo.tercero_por_documento(conn, s['documento_contraparte']) or \
            repo.crear_proveedor(conn, '6' if s['tipo_documento_contraparte'] == '6' else s['tipo_documento_contraparte'],
                                 s['documento_contraparte'], s['nombre_contraparte'])
        sug = repo.sugerencia(conn, s['documento_contraparte']) or {}
        item, cc = d.item_id or sug.get('item_id'), d.centro_costo or sug.get('centro_costo')
        if not item:
            raise ErrorNegocio(422, 'SIN_SUGERENCIA', 'no hay compras anteriores de este proveedor: indique el producto o servicio')
        lineas = []
        if s['tipo_comprobante'] == '02':
            lineas.append(Linea(item_id=item, cantidad=1, afectacion='30', base=s['total'], centro_costo=cc))
        else:
            if s['base_gravada']:
                lineas.append(Linea(item_id=item, cantidad=1, afectacion='10', base=s['base_gravada'], centro_costo=cc))
            if s['no_gravado']:
                lineas.append(Linea(item_id=item, cantidad=1, afectacion='30', base=s['no_gravado'], centro_costo=cc))
        compra = CompraNueva(tipo=s['tipo_comprobante'], proveedor_id=proveedor, serie=s['serie'][:4], numero=s['numero'], fecha_emision=s['fecha_emision'],
                             moneda='USD' if s['moneda'] == 'USD' else 'PEN', tipo_cambio=s['tipo_cambio'] if s['moneda'] == 'USD' else None,
                             lineas=lineas, borrador=True)
        return _registrar(conn, compra, 'sire')


def _tasa_igv(conn, d: CompraNueva, fecha: str):
    """D-271: la nota usa la tasa del comprobante que modifica; la factura o boleta de una MYPE de restaurante, hotel o alojamiento, la tasa
    especial vigente que consignó (Ley 31556 y Ley 32219); las demás, la general (18 %, IGV más IPM)."""
    if d.tipo in ('07', '08') and d.referencia_id:
        t = repo.tasa_igv_de(conn, d.referencia_id)
        if t is not None:
            return t
    if d.igv_tasa_especial:
        t = repo.tasa(conn, 'igv', 'especial', fecha)
        if t is None:
            raise ErrorNegocio(422, 'DATOS', f'la tasa especial del IGV no está vigente el {fecha}')
        return t['tasa']
    return repo.tasa(conn, 'igv', 'general', fecha)['tasa']
