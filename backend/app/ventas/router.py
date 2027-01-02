"""Ventas con alcance registro (D-103, D-107): registro de comprobantes emitidos con su asiento automático. La emisión
electrónica (UBL, OSE/PSE) es el bloque 3.6 y espera al proveedor (P-51)."""
from datetime import date
from decimal import Decimal
from typing import Literal

from fastapi import APIRouter, Depends, Path, Query
from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.comun.errores import ErrorNegocio
from app.comun.sesion import token_actual
from app.db import transaccion
from app.nucleo import sire_conciliacion as conciliacion
from app.nucleo.repositorio import avisos_tercero
from app.plataforma import eventos
from app.ventas import calculo
from app.ventas import repositorio as repo
from app.ventas import repositorio_baja as repo_baja

router = APIRouter(prefix='/api/ventas', tags=['ventas'])
UUID_RE = r'^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$'
PERIODO_RE = r'^[0-9]{4}-(0[1-9]|1[0-2])$'
IMPORTE = Field(ge=0, max_digits=16, decimal_places=2)
DEVOLUCION = ('01', '06', '07')
TIPOS = {'01': 'FV', '03': 'BV', '07': 'NCV', '08': 'NDV'}
EVENTOS = {'01': 'ventas.factura', '03': 'ventas.boleta', '07': 'ventas.nota_credito', '08': 'ventas.nota_debito'}


class Estricto(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)


class Linea(Estricto):
    item_id: str = Field(pattern=UUID_RE)
    descripcion: str | None = Field(default=None, min_length=1, max_length=250)
    cantidad: Decimal = Field(gt=0, max_digits=20, decimal_places=6)
    afectacion: Literal['10', '20', '30', '40'] = '10'
    base: Decimal = IMPORTE
    centro_costo: str | None = Field(default=None, pattern=r'^[A-Z0-9_]{1,12}$')
    almacen: str | None = Field(default=None, pattern=r'^[A-Z0-9_-]{1,20}$')
    objeto_id: str | None = Field(default=None, pattern=UUID_RE)   # D-215: servicio prestado para el objeto de costo (el viaje)


class VentaNueva(Estricto):
    tipo: Literal['01', '03', '07', '08']
    cliente_id: str = Field(pattern=UUID_RE)
    serie: str = Field(pattern=r'^[A-Z0-9]{4}$')
    numero: str = Field(pattern=r'^[0-9]{1,8}$')
    fecha_emision: date
    fecha_vencimiento: date | None = None
    fecha_contable: date | None = None
    moneda: Literal['PEN', 'USD'] = 'PEN'
    tipo_cambio: Decimal | None = Field(default=None, gt=0, max_digits=12, decimal_places=6)
    lineas: list[Linea] = Field(min_length=1, max_length=200)
    detraccion_codigo: str | None = Field(default=None, pattern=r'^[0-9]{3}$')
    # D-247: transporte de carga (027): valor referencial del servicio en soles, carga efectiva × valor por TM de la ruta (D.S. 020-2021-MTC)
    detraccion_valor_referencial: Decimal | None = Field(default=None, gt=0, max_digits=18, decimal_places=2)
    referencia_id: str | None = Field(default=None, pattern=UUID_RE)
    motivo: str | None = Field(default=None, pattern=r'^[0-9]{2}$')
    embarque_id: str | None = Field(default=None, pattern=UUID_RE)   # D-195: factura de exportación del embarque de Comercial
    # D-271: MYPE de restaurante, hotel o alojamiento (Ley 31556): sin indicar, sigue la opción de la empresa; false emite a la tasa general
    igv_tasa_especial: bool | None = None
    borrador: bool = False

    @model_validator(mode='after')
    def coherente(self):
        if (self.moneda == 'USD') != (self.tipo_cambio is not None):
            raise ValueError('el tipo de cambio va solo, y siempre, con moneda USD')
        if self.tipo in ('07', '08') and self.igv_tasa_especial is not None:
            raise ValueError('la nota de crédito o débito usa la tasa de IGV del comprobante que modifica')
        if self.tipo in ('07', '08') and not (self.referencia_id and self.motivo):
            raise ValueError('la nota de crédito o débito exige referencia_id y motivo')
        if self.tipo not in ('07', '08') and (self.referencia_id or self.motivo):
            raise ValueError('referencia_id y motivo son solo para notas de crédito o débito')
        if self.tipo == '03' and any(x.afectacion == '40' for x in self.lineas):
            raise ValueError('la exportación se factura: no va en boleta')
        if self.tipo == '07' and self.motivo in ('03', '13'):
            raise ValueError('la nota de crédito por corrección de descripción o ajuste de fechas no tiene importe: no se registra aquí')
        if self.detraccion_codigo and self.tipo != '01':
            raise ValueError('la detracción solo va en una factura')
        if self.detraccion_valor_referencial is not None and self.detraccion_codigo != '027':
            raise ValueError('el valor referencial va solo con la detracción 027 del transporte de carga')
        if self.embarque_id and (self.tipo != '01' or any(x.afectacion != '40' for x in self.lineas)):
            raise ValueError('el embarque se factura con una factura de exportación: todas sus líneas con afectación 40')
        if self.fecha_vencimiento and self.fecha_vencimiento < self.fecha_emision:
            raise ValueError('el vencimiento no puede ser anterior a la emisión')
        return self


def _confirmar(conn, documento_id: str, tipo: str) -> dict:
    """Confirma con la numeración interna, publica el evento y deja que Contabilidad (si está habilitada) genere el asiento."""
    v = repo.venta(conn, documento_id)
    repo.confirmar(conn, documento_id, TIPOS[tipo])
    lineas = repo.lineas_para_evento(conn, documento_id)
    kardex = [{'linea': x['linea'], 'tipo': 'venta', 'item_id': x['item_id'], 'ubicacion_id': x['ubicacion_id'], 'cantidad': str(x['cantidad'])}
              for x in lineas if x['ubicacion_id']]
    # D-111: la nota de crédito por devolución (catálogo 09: 01 anulación, 06 total, 07 por ítem) mueve el almacén al mismo costo
    # con que el bien entró (compra) o salió (venta); el almacén es el del comprobante que modifica
    if tipo == '07' and v['motivo'] in DEVOLUCION and eventos.habilitado(conn, 'almacenes', v['fecha_contable']):
        kardex += [{'linea': x['linea'], 'tipo': 'devolucion_venta', 'item_id': x['item_id'], 'cantidad': str(x['cantidad']), 'referencia_id': v['referencia_id']}
                   for x in lineas if x['afecta_almacen']]
    datos = {**calculo.datos_evento(tipo, v['motivo'], v, lineas), **({'kardex': kardex} if kardex else {}), 'glosa': f"{v['tipo_nombre']} {v['serie']}-{v['numero']} · {v['cliente_nombre']}"[:200],
             # D-127: lo que Tesorería necesita para la cartera por cobrar (sin leer las tablas de Ventas)
             'cartera': {'lado': 'cobrar', 'tercero_id': v['cliente_id'], 'comprobante': f"{v['serie']}-{v['numero']}", 'fecha': v['fecha_emision'],
                         'vencimiento': v['fecha_vencimiento'], 'moneda': v['moneda'], 'total': format(v['total'], 'f'), 'signo': -1 if tipo == '07' else 1,
                         'detraccion': format(v['detraccion_importe'], 'f') if v['detraccion_importe'] else None, 'referencia_id': v['referencia_id']}}
    servicios = calculo.servicios(lineas, v['tipo_cambio'], -1 if tipo == '07' else 1)
    if servicios:                                       # D-215: Transporte mide el margen del viaje contra lo facturado
        datos['servicio'] = {'comprobante_id': documento_id, 'comprobante': f"{v['serie']}-{v['numero']}", 'fecha': v['fecha_emision'], 'objetos': servicios}
    exportada = repo.factura_exportada(conn, v['referencia_id']) if tipo in ('07', '08') else None
    if exportada:                                       # D-201: Comercial controla la rectificación de la DAM del embarque
        datos['exportacion'] = {**exportada, 'tipo': tipo, 'comprobante': f"{v['serie']}-{v['numero']}", 'fecha': v['fecha_emision'], 'motivo': v['motivo'],
                                'moneda': v['moneda'], 'importe': format(v['total'], 'f')}
    _, resultado = eventos.publicar(conn, EVENTOS[tipo], documento_id, datos, v['fecha_contable'])
    asiento = resultado.get('contabilidad', {}).get('asiento_id') if 'contabilidad' in resultado else None
    if 'contabilidad' in resultado and asiento is None:
        raise ErrorNegocio(409, 'SIN_ASIENTO', 'la venta no genera asiento con la plantilla vigente')
    return {**repo.venta(conn, documento_id), 'asiento_id': asiento, 'avisos': avisos_tercero(conn, v['cliente_id'])}


@router.post('', status_code=201)
def registrar(d: VentaNueva, token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        return _registrar(conn, d, repo.origen_pantalla(conn))


def _registrar(conn, d: VentaNueva, origen: str) -> dict:
    repo.exigir_permiso(conn)
    fecha = d.fecha_emision.isoformat()
    numero = d.numero.lstrip('0') or '0'
    if numero == '0':
        raise ErrorNegocio(422, 'DATOS', 'el número del comprobante debe ser mayor que cero')
    if repo.cliente(conn, d.cliente_id) is None:
        raise ErrorNegocio(404, 'NO_EXISTE', 'cliente inexistente')
    items = repo.items(conn, list({x.item_id for x in d.lineas}))
    faltan = sorted({x.item_id for x in d.lineas} - set(items))
    if faltan:
        raise ErrorNegocio(404, 'NO_EXISTE', f'ítem inexistente: {faltan[0]}')
    cc = repo.centros(conn, sorted({x.centro_costo for x in d.lineas if x.centro_costo}))
    sin_cc = sorted({x.centro_costo for x in d.lineas if x.centro_costo} - set(cc))
    if sin_cc:
        raise ErrorNegocio(404, 'NO_EXISTE', f'centro de costo inexistente: {sin_cc[0]}')
    pedidos_objeto = sorted({x.objeto_id for x in d.lineas if x.objeto_id})
    if set(pedidos_objeto) - set(repo.objetos(conn, pedidos_objeto)):
        raise ErrorNegocio(404, 'NO_EXISTE', 'objeto de costo inexistente')
    if (d.tipo in ('01', '03') or (d.tipo == '08' and d.motivo == '02')) and eventos.habilitado(conn, 'contabilidad', (d.fecha_contable or d.fecha_emision).isoformat()):
        sin_cuenta = sorted({items[x.item_id]['rubro'] for x in d.lineas if not items[x.item_id]['cuenta_venta']})
        if sin_cuenta:
            raise ErrorNegocio(422, 'DATOS', f'el rubro {sin_cuenta[0]} no tiene cuenta de venta: complétela en «Rubros»')
    if d.embarque_id:
        emb = repo.embarque(conn, d.embarque_id)
        if emb is None or emb['tipo'] != 'EMB':
            raise ErrorNegocio(404, 'NO_EXISTE', 'embarque inexistente')
        if emb['estado'] != 'confirmado' or emb['cliente_id'] != d.cliente_id:
            raise ErrorNegocio(422, 'DATOS', 'el embarque debe estar vigente y ser del mismo cliente de la factura')
        ya = repo.factura_del_embarque(conn, d.embarque_id)
        if ya:
            raise ErrorNegocio(409, 'EXISTE', f'el embarque ya tiene la factura {ya}')
    if repo.existe(conn, d.tipo, d.serie, numero):
        raise ErrorNegocio(409, 'EXISTE', f'el comprobante {d.serie}-{numero} ya está registrado')
    ub = {}
    con_almacen = eventos.habilitado(conn, 'almacenes', (d.fecha_contable or d.fecha_emision).isoformat())
    pedidos = sorted({x.almacen for x in d.lineas if x.almacen})
    if pedidos and not con_almacen:
        raise ErrorNegocio(422, 'DATOS', 'el módulo Almacenes no está activo: la línea no lleva almacén')
    if con_almacen and d.tipo in ('01', '03'):
        sin = [x for x in d.lineas if items[x.item_id]['afecta_almacen'] and not x.almacen]
        if sin:
            raise ErrorNegocio(422, 'DATOS', f'indique el almacén de la línea {d.lineas.index(sin[0]) + 1}: es un bien que ingresa al kárdex')
        ub = repo.ubicaciones(conn, pedidos)
        if set(pedidos) - set(ub):
            raise ErrorNegocio(404, 'NO_EXISTE', f'almacén inexistente: {sorted(set(pedidos) - set(ub))[0]}')
    if ub and eventos.habilitado(conn, 'contabilidad', (d.fecha_contable or d.fecha_emision).isoformat()):
        sin = sorted({items[x.item_id]['rubro'] for x in d.lineas if x.almacen and not (items[x.item_id]['cuenta_costo_venta'] and items[x.item_id]['cuenta_existencia'])})
        if sin:
            raise ErrorNegocio(422, 'DATOS', f'el rubro {sin[0]} no tiene cuenta de costo de ventas o de existencias: complétela en «Rubros»')
    tasa_igv = _tasa_igv(conn, d, fecha)
    lineas = [{'item_id': x.item_id, 'descripcion': x.descripcion or items[x.item_id]['descripcion'], 'cantidad': x.cantidad,
               'afectacion': x.afectacion, 'base': x.base, 'centro_costo_id': cc[x.centro_costo]['id'] if x.centro_costo else None,
               'ubicacion_id': ub.get(x.almacen), 'objeto_costo_id': x.objeto_id}
              for x in d.lineas]
    tot = calculo.totales(lineas, tasa_igv)
    if tot['total'] <= 0:
        raise ErrorNegocio(422, 'DATOS', 'el comprobante debe tener un total mayor que cero')
    cab = {'cliente_id': d.cliente_id, 'tipo': d.tipo, 'serie': d.serie, 'numero': numero, 'fecha_emision': fecha,
           'fecha_vencimiento': d.fecha_vencimiento.isoformat() if d.fecha_vencimiento else None,
           'fecha_contable': (d.fecha_contable or d.fecha_emision).isoformat(), 'moneda': d.moneda, 'tipo_cambio': d.tipo_cambio,
           **tot, 'detraccion_codigo': None, 'detraccion_importe': None, 'detraccion_valor_referencial': None, 'referencia_id': d.referencia_id, 'motivo': d.motivo, 'origen': origen,
           'embarque_id': d.embarque_id, 'tasa_igv': tasa_igv}
    if d.detraccion_codigo:
        t = repo.tasa(conn, 'detraccion', d.detraccion_codigo, fecha)
        if t is None:
            raise ErrorNegocio(422, 'DATOS', f'el código de detracción {d.detraccion_codigo} no existe o no está vigente')
        # D-247: en el transporte de carga la base es el mayor entre el importe y el valor referencial (R.S. 073-2006/SUNAT)
        base = max(tot['total'] * (d.tipo_cambio or 1), d.detraccion_valor_referencial or 0)
        importe = calculo.detraccion(base, t['tasa'], t['monto_minimo'])
        if importe is None:
            raise ErrorNegocio(422, 'DATOS', f'la operación no supera S/ {t["monto_minimo"]}: no corresponde detracción')
        cab['detraccion_codigo'], cab['detraccion_importe'] = d.detraccion_codigo, importe
        cab['detraccion_valor_referencial'] = d.detraccion_valor_referencial
    if d.tipo in ('07', '08'):
        if not repo.catalogo(conn, 'cat09' if d.tipo == '07' else 'cat10', d.motivo):
            raise ErrorNegocio(422, 'DATOS', f'motivo {d.motivo} inexistente en el catálogo SUNAT')
        ref = repo.referencia(conn, d.referencia_id)
        if ref is None:
            raise ErrorNegocio(404, 'NO_EXISTE', 'comprobante de referencia inexistente')
        if ref['cliente_id'] != d.cliente_id or ref['estado'] != 'confirmado' or ref['tipo_comprobante'] not in ('01', '03'):
            raise ErrorNegocio(422, 'DATOS', 'la referencia debe ser una factura o boleta confirmada del mismo cliente')
        if repo_baja.dada_de_baja(conn, d.referencia_id):        # D-248
            raise ErrorNegocio(409, 'ESTADO', 'el comprobante que se modifica está dado de baja ante SUNAT')
        if d.tipo == '07' and tot['total'] > ref['total']:
            raise ErrorNegocio(422, 'DATOS', 'la nota de crédito no puede superar el total del comprobante que modifica')
    documento_id = repo.crear(conn, TIPOS[d.tipo], cab, lineas)
    if d.borrador:
        return {**repo.venta(conn, documento_id), 'asiento_id': None, 'avisos': avisos_tercero(conn, d.cliente_id)}
    return _confirmar(conn, documento_id, d.tipo)


@router.post('/{venta_id}/confirmar')
def confirmar(venta_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        repo.exigir_permiso(conn)
        v = repo.venta(conn, venta_id)
        if v is None:
            raise ErrorNegocio(404, 'NO_EXISTE', 'venta inexistente')
        if v['estado'] != 'borrador':
            raise ErrorNegocio(409, 'ESTADO', f'la venta está {v["estado"]}: solo se confirma un borrador')
        return _confirmar(conn, venta_id, v['tipo'])


@router.get('/catalogos')
def catalogos(fecha: date | None = None, token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        return repo.catalogos(conn, (fecha or date.today()).isoformat())


@router.get('')
def listar(periodo: str = Query(pattern=PERIODO_RE), token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        return repo.ventas(conn, periodo)


@router.get('/{venta_id}')
def detalle(venta_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        v = repo.venta(conn, venta_id)
        if v is None:
            raise ErrorNegocio(404, 'NO_EXISTE', 'venta inexistente')
        return {**v, 'avisos': avisos_tercero(conn, v['cliente_id'])}


# ---- SIRE: conciliación con la propuesta RVIE y bandeja de revisión (D-104) ----
class Sugerido(Estricto):
    item_id: str | None = Field(default=None, pattern=UUID_RE)
    centro_costo: str | None = Field(default=None, pattern=r'^[A-Z0-9_]{1,12}$')


@router.get('/sire/conciliacion')
def conciliar(periodo: str = Query(pattern=PERIODO_RE), token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        sire = repo.sire_ventas(conn, periodo)
        for s in sire:
            s['fecha_emision'] = s['fecha_emision'].isoformat()
        nexia = repo.ventas_para_conciliar(conn, periodo, [conciliacion.llave(s) for s in sire])
        filas_ = conciliacion.conciliar(sire, nexia, 'venta')
    resumen = {e: sum(1 for f in filas_ if f['estado'] == e) for e in ('conciliado', 'diferencia', 'falta_en_nexia', 'falta_en_sire')}
    return {'periodo': periodo, 'resumen': resumen, 'comprobantes': filas_}


@router.post('/sire/{sire_id}/borrador', status_code=201)
def borrador_desde_sire(d: Sugerido, sire_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    """Crea en borrador la venta que está en el RVIE y falta en NEX.IA, con el ítem y el centro de costo indicados o los
    de la última venta al mismo cliente. No genera asiento: el contador revisa y confirma (D-104)."""
    with transaccion(token) as conn:
        repo.exigir_permiso(conn)
        s = repo.sire_venta(conn, sire_id)
        if s is None:
            raise ErrorNegocio(404, 'NO_EXISTE', 'comprobante SIRE inexistente')
        if s['tipo_comprobante'] not in ('01', '03'):
            raise ErrorNegocio(422, 'DATOS', 'las notas de crédito y débito se registran desde «Registrar venta»')
        if s['otros']:
            raise ErrorNegocio(422, 'DATOS', 'el comprobante tiene ISC u otros tributos: regístrelo desde «Registrar venta»')
        if repo.ventas_para_conciliar(conn, '0000-00', [conciliacion.llave(s)]):
            raise ErrorNegocio(409, 'EXISTE', 'el comprobante ya está registrado en NEX.IA')
        cliente = repo.tercero_por_documento(conn, s['documento_contraparte']) or \
            repo.crear_cliente(conn, s['tipo_documento_contraparte'], s['documento_contraparte'], s['nombre_contraparte'])
        sug = repo.sugerencia(conn, s['documento_contraparte']) or {}
        item, cc = d.item_id or sug.get('item_id'), d.centro_costo or sug.get('centro_costo')
        if not item:
            raise ErrorNegocio(422, 'SIN_SUGERENCIA', 'no hay ventas anteriores a este cliente: indique el producto o servicio')
        lineas = [Linea(item_id=item, cantidad=1, afectacion=a, base=s[k], centro_costo=cc)
                  for a, k in (('10', 'base_gravada'), ('40', 'exportacion'), ('30', 'no_gravado')) if s[k]]
        try:
            venta = VentaNueva(tipo=s['tipo_comprobante'], cliente_id=cliente, serie=s['serie'], numero=s['numero'], fecha_emision=s['fecha_emision'],
                               moneda='USD' if s['moneda'] == 'USD' else 'PEN', tipo_cambio=s['tipo_cambio'] if s['moneda'] == 'USD' else None,
                               lineas=lineas, borrador=True)
        except ValueError as ex:
            raise ErrorNegocio(422, 'DATOS', 'el comprobante del RVIE no tiene el formato de un comprobante de venta (serie de 4 caracteres, '
                                             'número de hasta 8 dígitos, moneda PEN o USD): regístrelo desde «Registrar venta»') from ex
        return _registrar(conn, venta, 'sire')


def _tasa_igv(conn, d: VentaNueva, fecha: str):
    """D-271: la nota usa la tasa del comprobante que modifica; la MYPE de restaurante, hotel o alojamiento con la opción activa usa la tasa
    especial vigente (Ley 31556 y Ley 32219), salvo que la venta pida la general; los demás, la general (18 %, IGV más IPM)."""
    if d.tipo in ('07', '08') and d.referencia_id:
        t = repo.tasa_igv_de(conn, d.referencia_id)
        if t is not None:
            return t
    empresa = repo.usa_tasa_especial(conn)
    if d.igv_tasa_especial and not empresa:
        raise ErrorNegocio(422, 'DATOS', 'la empresa no aplica la tasa especial del IGV: actívela en «Datos de la empresa»')
    if d.igv_tasa_especial if d.igv_tasa_especial is not None else empresa:
        t = repo.tasa(conn, 'igv', 'especial', fecha)
        if t:
            return t['tasa']
        if d.igv_tasa_especial:
            raise ErrorNegocio(422, 'DATOS', f'la tasa especial del IGV no está vigente el {fecha}')
    return repo.tasa(conn, 'igv', 'general', fecha)['tasa']
