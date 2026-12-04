"""NEXIA Manufactura: orden de servicio al taller y tabla de descuentos (D-181).

La etapa de la OP que hace un taller con RUC lleva su orden de servicio: el servicio, el precio por prenda en soles o dólares, la condición
de pago, el lugar y las fechas de entrega, el detalle por color y talla, y las cláusulas y descuentos que se imprimen para el taller (los
talleres trabajan con cuaderno: la orden impresa es su documento). Las prendas que salen al taller y las que vuelven son los partes de
avance de esa etapa. Al liquidar se aplican los descuentos de la tabla de la empresa (faltantes al precio FOB, montos por prenda y lo que
pase la tolerancia de fallas) y queda el neto que el taller factura: Pablo, 03/12, el descuento se aplica rebajando la factura del taller.
La factura llega de Compras por evento (D-013) y se controla contra el neto liquidado."""
import io
import textwrap
from datetime import date
from decimal import ROUND_FLOOR, ROUND_HALF_UP, Decimal
from typing import Literal

from fastapi import APIRouter, Depends, Path, Query
from fastapi.responses import Response
from pydantic import Field, model_validator
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfgen.canvas import Canvas

from app.comun.errores import ErrorNegocio
from app.comun.sesion import token_actual
from app.db import transaccion
from app.manufactura import repositorio_talleres as repo
from app.manufactura.router import ETAPA, UUID_RE, Anulacion, Estricto, _abrir, _op

router = APIRouter(prefix='/api/manufactura', tags=['manufactura'])
CODIGO = r'^[A-Za-z0-9_]{2,15}$'
SIMBOLO = {'PEN': 'S/', 'USD': 'US$'}
C2 = Decimal('0.01')


class Descuento(Estricto):
    codigo: str = Field(pattern=CODIGO)
    nombre: str = Field(min_length=2, max_length=80)
    base: Literal['prenda', 'fob']
    valor: Decimal | None = Field(default=None, gt=0, max_digits=12, decimal_places=4)
    moneda: Literal['PEN', 'USD'] | None = None
    con_tolerancia: bool = False

    @model_validator(mode='after')
    def coherente(self):
        self.codigo = self.codigo.upper()
        if (self.valor is None, self.moneda is None) != ((False, False) if self.base == 'prenda' else (True, True)):
            raise ValueError('el descuento por prenda lleva valor y moneda; el del precio FOB, ninguno de los dos')
        return self


class TablaDescuentos(Estricto):
    descuentos: list[Descuento] = Field(max_length=50)

    @model_validator(mode='after')
    def sin_repetir(self):
        if len({d.codigo for d in self.descuentos}) < len(self.descuentos):
            raise ValueError('cada descuento va una sola vez')
        return self


class Clausulas(Estricto):
    clausulas: list[str] = Field(max_length=30)

    @model_validator(mode='after')
    def largo(self):
        self.clausulas = [c.strip() for c in self.clausulas]
        if any(not 5 <= len(c) <= 300 for c in self.clausulas):
            raise ValueError('cada cláusula tiene de 5 a 300 caracteres')
        return self


class OrdenServicio(Estricto):
    etapa: str = Field(pattern=ETAPA)
    fecha: date
    servicio: str = Field(min_length=3, max_length=80)
    moneda: Literal['PEN', 'USD']
    precio: Decimal = Field(gt=0, max_digits=12, decimal_places=4)
    precio_fob: Decimal | None = Field(default=None, gt=0, max_digits=12, decimal_places=4)
    tolerancia: Decimal = Field(default=Decimal('1'), ge=0, lt=100, max_digits=5, decimal_places=2)
    condicion_pago: str = Field(min_length=3, max_length=60)
    lugar_entrega: str = Field(min_length=3, max_length=120)
    entrega_desde: date
    entrega_hasta: date
    observacion: str | None = Field(default=None, min_length=2, max_length=200)

    @model_validator(mode='after')
    def fechas(self):
        self.etapa = self.etapa.upper()
        if self.entrega_desde < self.fecha or self.entrega_hasta < self.entrega_desde:
            raise ValueError('la entrega va desde la fecha de la orden y su fin no es anterior a su inicio')
        return self


class DescuentoAplicado(Estricto):
    codigo: str = Field(pattern=CODIGO)
    cantidad: int = Field(ge=1, le=1_000_000)


class Liquidacion(Estricto):
    fecha: date
    descuentos: list[DescuentoAplicado] = Field(default_factory=list, max_length=50)

    @model_validator(mode='after')
    def sin_repetir(self):
        for d in self.descuentos:
            d.codigo = d.codigo.upper()
        if len({d.codigo for d in self.descuentos}) < len(self.descuentos):
            raise ValueError('cada descuento va una sola vez')
        return self


def _dinero(moneda: str, x: Decimal) -> str:
    return f'{SIMBOLO[moneda]} {x:,.2f}'


@router.get('/descuentos-taller')
def ver_descuentos(token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        _abrir(conn, date.today().isoformat(), permiso=False)
        return repo.descuentos(conn)


@router.put('/descuentos-taller')
def cambiar_descuentos(d: TablaDescuentos, token: str = Depends(token_actual)):
    """La tabla de descuentos al taller de la empresa. Un descuento ya aplicado en una liquidación no se quita."""
    with transaccion(token) as conn:
        _abrir(conn, date.today().isoformat())
        usados = repo.descuentos_en_uso(conn, [x.codigo for x in d.descuentos])
        if usados:
            raise ErrorNegocio(409, 'EN_USO', f"no se puede quitar {', '.join(usados)}: ya se aplicó en una liquidación")
        repo.reemplazar_descuentos(conn, [x.model_dump() for x in d.descuentos])
        return repo.descuentos(conn)


@router.get('/clausulas-taller')
def ver_clausulas(token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        _abrir(conn, date.today().isoformat(), permiso=False)
        return repo.clausulas(conn)


@router.put('/clausulas-taller')
def cambiar_clausulas(d: Clausulas, token: str = Depends(token_actual)):
    """Las cláusulas que se imprimen en cada orden de servicio, en su orden."""
    with transaccion(token) as conn:
        _abrir(conn, date.today().isoformat())
        repo.reemplazar_clausulas(conn, d.clausulas)
        return repo.clausulas(conn)


def _detalle(conn, orden_id: str) -> dict:
    o = repo.orden(conn, orden_id)
    if o is None:
        raise ErrorNegocio(404, 'NO_EXISTE', 'orden de servicio inexistente')
    mov = repo.movimiento(conn, o['op_id'], o['etapa'])
    liq = repo.liquidacion(conn, orden_id)
    facturas = repo.facturas(conn, orden_id)
    alertas = [f"la factura {f['comprobante']} está en {f['moneda']} y la orden en {o['moneda']}" for f in facturas if f['moneda'] != o['moneda']]
    facturado = sum((f['importe'] for f in facturas if f['moneda'] == o['moneda']), Decimal('0.00'))
    if liq is None and facturas:
        alertas.append('el taller facturó y la orden aún no se liquida')
    if liq is not None and facturado > liq['neto']:
        alertas.append(f"facturó {_dinero(o['moneda'], facturado - liq['neto'])} más que lo liquidado: la factura debe venir rebajada con los descuentos")
    if mov['en_taller']:
        alertas.append(f"el taller tiene {mov['en_taller']:f} prendas de la OP en su poder")
    por_facturar = max(liq['neto'] - facturado, Decimal('0.00')) if liq else None
    return {**o, 'tallas': repo.tallas(conn, o['op_id']), 'paquetes': repo.paquetes_de_orden(conn, orden_id), 'movimiento': mov, 'liquidacion': liq, 'facturas': facturas,
            'control': {'facturado': facturado, 'por_facturar': por_facturar, 'alertas': alertas}}


@router.post('/ops/{op_id}/ordenes-servicio', status_code=201)
def emitir(d: OrdenServicio, op_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    """Orden de servicio al taller de una etapa de la OP que va con tercero; una vigente por etapa."""
    with transaccion(token) as conn:
        _abrir(conn, d.fecha.isoformat())
        x = _op(conn, op_id)
        if x['estado'] not in ('abierta', 'en_proceso'):
            raise ErrorNegocio(409, 'ESTADO', f"la OP {x['registro']} está {x['estado'].replace('_', ' ')}")
        r = repo.etapa_op(conn, op_id, d.etapa)
        if r is None:
            raise ErrorNegocio(422, 'DATOS', f"la etapa {d.etapa} no está en la ruta de la OP {x['registro']}")
        if r['destino'] != 'tercero':
            raise ErrorNegocio(422, 'DATOS', f"{r['nombre']} se hace en planta: no lleva orden de servicio")
        if d.fecha < date.fromisoformat(x['fecha']):
            raise ErrorNegocio(422, 'DATOS', 'la orden de servicio no puede ser anterior a la OP')
        if (previa := repo.vigente(conn, op_id, d.etapa)) is not None:
            raise ErrorNegocio(409, 'DUPLICADO', f"la OP {x['registro']} ya tiene la orden de servicio {previa} para {r['nombre']}")
        doc = repo.crear(conn, {**d.model_dump(mode='json'), 'op_id': op_id, 'tercero_id': r['tercero_id']})
        return _detalle(conn, doc)


@router.get('/ordenes-servicio')
def listar(estado: Literal['emitida', 'liquidada', 'anulada'] | None = Query(default=None), token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        _abrir(conn, date.today().isoformat(), permiso=False)
        return repo.ordenes(conn, estado)


@router.get('/ordenes-servicio/{orden_id}')
def ver(orden_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    """La orden con sus tallas, lo enviado y devuelto por el taller, la liquidación y el control de su factura."""
    with transaccion(token) as conn:
        _abrir(conn, date.today().isoformat(), permiso=False)
        return _detalle(conn, orden_id)


@router.post('/ordenes-servicio/{orden_id}/liquidacion', status_code=201)
def liquidar(d: Liquidacion, orden_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    """Servicio por las prendas devueltas (buenas y de segunda) al precio pactado, menos los descuentos de la tabla de la empresa: los
    faltantes al precio FOB de la orden, los montos por prenda y, en los descuentos con tolerancia, solo lo que pase el % de la orden sobre
    las prendas enviadas. El neto es lo que el taller factura."""
    with transaccion(token) as conn:
        _abrir(conn, d.fecha.isoformat())
        o = _detalle(conn, orden_id)
        if o['estado'] != 'emitida':
            raise ErrorNegocio(409, 'ESTADO', f"la orden de servicio {o['registro']} está {o['estado']}")
        if d.fecha < date.fromisoformat(o['fecha']):
            raise ErrorNegocio(422, 'DATOS', 'la liquidación no puede ser anterior a la orden de servicio')
        mov = o['movimiento']
        if not mov['enviadas']:
            raise ErrorNegocio(409, 'ESTADO', f"el taller aún no recibe prendas de la OP {o['op']}")
        if mov['en_taller']:
            raise ErrorNegocio(409, 'ESTADO', f"el taller aún tiene {mov['en_taller']:f} prendas: registre su devolución o su merma antes de liquidar")
        tabla = {x['codigo']: x for x in repo.descuentos(conn)}
        if faltan := [x.codigo for x in d.descuentos if x.codigo not in tabla]:
            raise ErrorNegocio(422, 'DATOS', f"descuento inexistente en la tabla: {', '.join(faltan)}")
        libres = (mov['enviadas'] * o['tolerancia'] / 100).to_integral_value(ROUND_FLOOR)
        detalle = []
        for x in d.descuentos:
            t = tabla[x.codigo]
            if x.cantidad > mov['enviadas']:
                raise ErrorNegocio(422, 'DATOS', f"{t['nombre']}: {x.cantidad} prendas y al taller se enviaron {mov['enviadas']:f}")
            if t['base'] == 'fob':
                if o['precio_fob'] is None:
                    raise ErrorNegocio(422, 'DATOS', f"{t['nombre']} se cobra al precio FOB y la orden {o['registro']} no lo tiene")
                v = o['precio_fob']
            else:
                if t['moneda'] != o['moneda']:
                    raise ErrorNegocio(422, 'DATOS', f"{t['nombre']} está en {t['moneda']} y la orden en {o['moneda']}")
                v = t['valor']
            cobradas = max(x.cantidad - int(libres), 0) if t['con_tolerancia'] else x.cantidad
            detalle.append({'codigo': t['codigo'], 'nombre': t['nombre'], 'cantidad': x.cantidad, 'cobradas': cobradas, 'valor': v,
                            'importe': (cobradas * v).quantize(C2, ROUND_HALF_UP)})
        recibidas = mov['buenas'] + mov['segunda']
        bruto = (recibidas * o['precio']).quantize(C2, ROUND_HALF_UP)
        total = sum((x['importe'] for x in detalle), Decimal('0.00'))
        if total > bruto:
            raise ErrorNegocio(422, 'DATOS', f"los descuentos ({_dinero(o['moneda'], total)}) superan el servicio ({_dinero(o['moneda'], bruto)})")
        repo.liquidar(conn, orden_id, {'fecha': d.fecha.isoformat(), 'enviadas': mov['enviadas'], 'recibidas': recibidas, 'bruto': bruto, 'descuentos': total,
                                       'neto': bruto - total}, detalle)
        return _detalle(conn, orden_id)


@router.post('/ordenes-servicio/{orden_id}/anulacion')
def anular(d: Anulacion, orden_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    """Se anula la orden de servicio emitida que aún no tiene factura del taller ni paquetes enviados (D-182)."""
    with transaccion(token) as conn:
        _abrir(conn, date.today().isoformat())
        o = _detalle(conn, orden_id)
        if o['estado'] != 'emitida':
            raise ErrorNegocio(409, 'ESTADO', f"la orden de servicio {o['registro']} está {o['estado']}")
        if o['facturas']:
            raise ErrorNegocio(409, 'ESTADO', f"la orden de servicio {o['registro']} ya tiene factura del taller: no se anula")
        if o['paquetes']:
            raise ErrorNegocio(409, 'ESTADO', f"la orden de servicio {o['registro']} ya tiene paquetes enviados al taller: no se anula")
        repo.anular(conn, orden_id, d.motivo)
        return _detalle(conn, orden_id)


@router.get('/ordenes-servicio/{orden_id}/pdf')
def pdf(orden_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    """La orden de servicio impresa para el taller, con sus tallas, cláusulas y descuentos."""
    with transaccion(token) as conn:
        _abrir(conn, date.today().isoformat(), permiso=False)
        o = _detalle(conn, orden_id)
        contenido = imprimir(repo.empresa_actual(conn), o, repo.clausulas(conn), repo.descuentos(conn), repo.tasa_igv(conn, o['fecha']))
        return Response(content=contenido, media_type='application/pdf',
                        headers={'Content-Disposition': f'inline; filename="orden_servicio_{o["registro"]}.pdf"', 'Cache-Control': 'no-store'})


def condiciones(o: dict, clausulas: list[dict], descuentos: list[dict]) -> list[str]:
    """Las cláusulas de la empresa y, después, su tabla de descuentos en la moneda de la orden."""
    lineas = [c['texto'] for c in clausulas]
    for t in descuentos:
        if t['base'] == 'fob':
            texto = f"{t['nombre']}: se descuentan al precio FOB" + (f" de {_dinero(o['moneda'], o['precio_fob'])} por prenda" if o['precio_fob'] else '')
        else:
            texto = f"{t['nombre']}: {SIMBOLO[t['moneda']]} {t['valor'].normalize():f} por prenda"
        if t['con_tolerancia']:
            texto += f" (se cobra lo que pase el {o['tolerancia'].normalize():f} % de las prendas enviadas)"
        lineas.append(texto)
    return lineas


def imprimir(empresa: dict, o: dict, clausulas: list[dict], descuentos: list[dict], igv) -> bytes:
    buf = io.BytesIO()
    lienzo = Canvas(buf, pagesize=A4)
    lienzo.setTitle(f"Orden de servicio {o['registro']}")
    ancho, alto = A4
    m = 15 * mm
    x0, x1, y = m, ancho - m, alto - m

    def salto(y, n=6 * mm):
        y -= n
        if y < m + 30 * mm:
            lienzo.showPage(); lienzo.setFont('Helvetica', 9)
            return alto - m
        return y

    lienzo.setFont('Helvetica-Bold', 13)
    lienzo.drawString(x0, y - 6 * mm, empresa['razon_social'])
    lienzo.setFont('Helvetica', 9)
    lienzo.drawString(x0, y - 11 * mm, f"RUC {empresa['ruc']}")
    lienzo.setFont('Helvetica-Bold', 12)
    lienzo.drawRightString(x1, y - 6 * mm, f"Orden de servicio {o['registro']}")
    lienzo.setFont('Helvetica', 9)
    lienzo.drawRightString(x1, y - 11 * mm, f"Fecha {o['fecha']}" + (' · ANULADA' if o['estado'] == 'anulada' else ''))
    y -= 22 * mm
    for t in (f"Taller: {o['taller']} (RUC {o['ruc']})", f"Etapa: {o['etapa_nombre']} · OP {o['op']}" + (f" · pedido {o['pedido']}" if o['pedido'] else ''),
              f"Condición de pago: {o['condicion_pago']} · Moneda: {o['moneda']}", f"Entrega: del {o['entrega_desde']} al {o['entrega_hasta']} en {o['lugar_entrega']}"):
        lienzo.drawString(x0, y, t[:120]); y -= 5 * mm
    y -= 4 * mm
    lienzo.setFont('Helvetica-Bold', 9)
    for cx, t in ((x0, 'Cantidad'), (x0 + 22 * mm, 'Descripción')):
        lienzo.drawString(cx, y, t)
    lienzo.drawRightString(x1 - 30 * mm, y, 'P. unit.'); lienzo.drawRightString(x1, y, 'Total')
    lienzo.line(x0, y - 2 * mm, x1, y - 2 * mm)
    lienzo.setFont('Helvetica', 9)
    valor_venta = (o['cantidad'] * o['precio']).quantize(C2, ROUND_HALF_UP)
    y -= 6 * mm
    lienzo.drawString(x0, y, f"{o['cantidad'].normalize():f}")
    lienzo.drawString(x0 + 22 * mm, y, f"{o['servicio']} · {o['producto']} {o['descripcion']}"[:80])
    lienzo.drawRightString(x1 - 30 * mm, y, f"{o['precio'].normalize():f}"); lienzo.drawRightString(x1, y, f'{valor_venta:,.2f}')
    impuesto = (valor_venta * Decimal(igv)).quantize(C2, ROUND_HALF_UP)
    for etiqueta, v in (('Valor venta', valor_venta), (f"IGV {Decimal(igv) * 100:.0f} %", impuesto), ('Total', valor_venta + impuesto)):
        y -= 5 * mm
        lienzo.drawRightString(x1 - 30 * mm, y, etiqueta); lienzo.drawRightString(x1, y, _dinero(o['moneda'], v))
    if o['observacion']:
        y = salto(y); lienzo.drawString(x0, y, f"Observación: {o['observacion']}"[:120])
    if o['tallas']:
        y = salto(y, 9 * mm)
        lienzo.setFont('Helvetica-Bold', 9)
        lienzo.drawString(x0, y, 'Color'); lienzo.drawString(x0 + 60 * mm, y, 'Talla'); lienzo.drawRightString(x0 + 110 * mm, y, 'Prendas')
        lienzo.setFont('Helvetica', 9)
        for tl in o['tallas']:
            y = salto(y, 5 * mm)
            lienzo.drawString(x0, y, tl['color'][:30]); lienzo.drawString(x0 + 60 * mm, y, tl['talla']); lienzo.drawRightString(x0 + 110 * mm, y, str(tl['cantidad']))
    textos = condiciones(o, clausulas, descuentos)
    if textos:
        y = salto(y, 9 * mm)
        lienzo.setFont('Helvetica-Bold', 9)
        lienzo.drawString(x0, y, 'Condiciones')
        lienzo.setFont('Helvetica', 8)
        for i, t in enumerate(textos, 1):
            for j, trozo in enumerate(textwrap.wrap(t, 110)):
                y = salto(y, 4.5 * mm)
                lienzo.drawString(x0, y, (f'{i}. ' if j == 0 else '    ') + trozo)
    lienzo.setFont('Helvetica', 9)
    lienzo.line(x0, m + 15 * mm, x0 + 70 * mm, m + 15 * mm)
    lienzo.drawCentredString(x0 + 35 * mm, m + 10 * mm, 'Emitido por')
    lienzo.line(x1 - 70 * mm, m + 15 * mm, x1, m + 15 * mm)
    lienzo.drawCentredString(x1 - 35 * mm, m + 10 * mm, 'Conformidad del taller')
    lienzo.save()
    return buf.getvalue()
