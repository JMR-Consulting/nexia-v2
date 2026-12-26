"""Tesorería mínima (bloque 3.7, D-127): cuentas de caja y bancos, cartera por cobrar y por pagar, cobros y pagos que cancelan un
comprobante (D-091) con detracción, retención y diferencia de cambio. El asiento lo genera Contabilidad, si está habilitada."""
from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from typing import Literal

from fastapi import APIRouter, Depends, Path, Query
from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.comun.errores import ErrorNegocio
from app.comun.sesion import token_actual
from app.db import transaccion
from app.plataforma import eventos
from app.tesoreria import repositorio as repo

router = APIRouter(prefix='/api/tesoreria', tags=['tesoreria'])
UUID_RE = r'^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$'
IMPORTE = dict(max_digits=14, decimal_places=2)


class Estricto(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)


class CuentaNueva(Estricto):
    codigo: str = Field(pattern=r'^[A-Z0-9_]{1,12}$')
    nombre: str = Field(min_length=1, max_length=80)
    tipo: Literal['caja', 'banco', 'detracciones']
    moneda: Literal['PEN', 'USD']
    cuenta_contable: str | None = Field(default=None, pattern=r'^1[0-9]{5}$')
    numero: str | None = Field(default=None, min_length=1, max_length=40)
    saldo_inicial: Decimal = Field(default=Decimal('0.00'), **IMPORTE)
    fecha_inicial: date
    sobregiro: bool | None = None                           # D-177: por ahora todo banco tiene sobregiro; la caja y la de detracciones no

    @model_validator(mode='after')
    def detracciones_en_soles(self):
        if self.tipo == 'detracciones' and self.moneda != 'PEN':
            raise ValueError('la cuenta de detracciones del Banco de la Nación es en soles')
        if self.sobregiro and self.tipo != 'banco':
            raise ValueError('solo una cuenta de banco tiene sobregiro')
        if self.sobregiro is None:
            self.sobregiro = self.tipo == 'banco'
        return self


class Movimiento(Estricto):
    cuenta_id: str = Field(pattern=UUID_RE)
    documento_id: str = Field(pattern=UUID_RE)              # fila de la cartera que se cancela: el comprobante o el trabajador del documento (D-130)
    fecha: date
    importe: Decimal = Field(ge=0, **IMPORTE)               # lo que entra o sale de la cuenta, en la moneda del comprobante
    retencion: Decimal | None = Field(default=None, gt=0, **IMPORTE)
    tipo_cambio: Decimal | None = Field(default=None, gt=0, max_digits=12, decimal_places=6)
    operacion: str | None = Field(default=None, min_length=1, max_length=40)


class Cobro(Movimiento):
    detraccion: Decimal | None = Field(default=None, gt=0, **IMPORTE)   # la que el cliente depositó en nuestra cuenta del Banco de la Nación
    percepcion: Decimal | None = Field(default=None, gt=0, **IMPORTE)   # D-255: la percepción del IGV que cobramos como agente, incluida en el importe


class Pago(Movimiento):
    concepto: Literal['cancelacion', 'detraccion'] = 'cancelacion'      # detracción: depósito en la cuenta del proveedor en el Banco de la Nación


@router.get('/cuentas')
def listar_cuentas(token: str = Depends(token_actual)):
    """Cuentas de caja y bancos con su saldo según Tesorería (saldo inicial más cobros menos pagos)."""
    with transaccion(token) as conn:
        return repo.cuentas(conn)


@router.post('/cuentas', status_code=201)
def crear_cuenta(d: CuentaNueva, token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        repo.exigir_permiso(conn, 'tesoreria.cuenta.administrar')
        return repo.cuenta(conn, repo.crear_cuenta(conn, {**d.model_dump(), 'fecha_inicial': d.fecha_inicial.isoformat()}))


@router.get('/cartera')
def ver_cartera(lado: Literal['cobrar', 'pagar'], pendientes: bool = True, token: str = Depends(token_actual)):
    """Comprobantes por cobrar o por pagar con sus notas, lo cancelado, el saldo y la detracción pendiente."""
    with transaccion(token) as conn:
        return repo.cartera(conn, lado, pendientes)


@router.get('/cartera/{documento_id}')
def ver_documento(documento_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        d = repo.documento(conn, documento_id)
        if d is None:
            raise ErrorNegocio(404, 'NO_EXISTE', 'comprobante inexistente en la cartera')
        return {**d, 'movimientos': repo.movimientos_documento(conn, documento_id)}


@router.get('/movimientos')
def listar_movimientos(desde: date, hasta: date, cuenta_id: str | None = Query(default=None, pattern=UUID_RE), token: str = Depends(token_actual)):
    if hasta < desde or (hasta - desde).days > 366:
        raise ErrorNegocio(422, 'DATOS', 'el periodo va de una fecha a otra igual o posterior, de hasta un año')
    with transaccion(token) as conn:
        return repo.movimientos(conn, cuenta_id, desde.isoformat(), hasta.isoformat())


# D-252: comprobantes de compra en que se retiene el IGV y su tipo en el comprobante de retención
RETENIBLE = {'compras.factura': '01', 'compras.factura_orden': '01', 'compras.nota_debito': '08'}
# D-255: comprobantes de venta en que el agente de percepción cobra la percepción del IGV y su tipo en el comprobante de percepción
PERCEPTIBLE = {'ventas.factura': '01', 'ventas.boleta': '03', 'ventas.nota_debito': '08'}

def _registrar(conn, tipo: Literal['cobro', 'pago'], d: Movimiento, detraccion: Decimal | None, concepto: str, percepcion: Decimal | None = None) -> dict:
    repo.exigir_permiso(conn, 'tesoreria.movimiento.registrar')
    repo.bloquear(conn, d.documento_id)
    repo.bloquear_cuenta(conn, d.cuenta_id)
    doc = repo.documento(conn, d.documento_id)
    lado = 'cobrar' if tipo == 'cobro' else 'pagar'
    if doc is None or doc['lado'] != lado or doc['signo'] != 1:
        raise ErrorNegocio(404, 'NO_EXISTE', f'comprobante inexistente en la cartera por {lado}')
    c = repo.cuenta(conn, d.cuenta_id)
    if c is None or not c['activa']:
        raise ErrorNegocio(404, 'NO_EXISTE', 'cuenta de caja o banco inexistente o inactiva')
    if c['tipo'] == 'detracciones':
        raise ErrorNegocio(422, 'DATOS', 'la cuenta de detracciones no recibe cobros ni paga comprobantes: la detracción del cliente se indica en el cobro')
    if doc['clase'] != 'comprobante' and (detraccion or d.retencion or concepto != 'cancelacion'):
        raise ErrorNegocio(422, 'DATOS', 'el pago al personal no lleva detracción ni retención: las retenciones ya están en la planilla o en el recibo')
    if c['moneda'] != doc['moneda']:
        raise ErrorNegocio(422, 'DATOS', f"el comprobante es en {doc['moneda']} y la cuenta {c['codigo']} en {c['moneda']}")
    if (doc['moneda'] != 'PEN') != (d.tipo_cambio is not None):
        raise ErrorNegocio(422, 'DATOS', 'el tipo de cambio va solo, y siempre, con comprobantes en moneda extranjera')
    if percepcion:
        if doc['tipo_evento'] not in PERCEPTIBLE:
            raise ErrorNegocio(422, 'DATOS', 'la percepción se cobra con una factura, boleta o nota de débito de venta')
        if doc['moneda'] != 'PEN':
            raise ErrorNegocio(422, 'DATOS', 'la percepción se registra en cobros de comprobantes en soles')
        if detraccion or d.retencion:
            raise ErrorNegocio(422, 'DATOS', 'la percepción no va con detracción ni con retención en el mismo cobro')
        if percepcion >= d.importe:
            raise ErrorNegocio(422, 'DATOS', 'el importe del cobro incluye la percepción: debe ser mayor que ella')
    total = d.importe - (percepcion or 0) + (detraccion or 0) + (d.retencion or 0)
    if total == 0:
        raise ErrorNegocio(422, 'DATOS', 'el cobro o pago no tiene importe')
    if total > doc['saldo']:
        raise ErrorNegocio(422, 'DATOS', f"el saldo de {doc['comprobante']} es {doc['moneda']} {doc['saldo']}")
    en_soles = lambda v: v * (d.tipo_cambio or 1)
    detraccion_ahora = detraccion if tipo == 'cobro' else (d.importe if concepto == 'detraccion' else None)
    # el depósito en el Banco de la Nación va en soles enteros (P-57): se acepta hasta la pendiente redondeada al entero
    pendiente = doc['detraccion_pendiente'] or Decimal('0.00')
    entero = pendiente.quantize(Decimal('1'), ROUND_HALF_UP)
    tope = max(pendiente, entero)
    if detraccion_ahora and en_soles(detraccion_ahora) > tope:
        raise ErrorNegocio(422, 'DATOS', f"la detracción pendiente de {doc['comprobante']} es S/ {doc['detraccion_pendiente'] or Decimal('0.00')} (depósito redondeado: S/ {entero})")
    queda = c['saldo'] - d.importe if tipo == 'pago' else c['saldo'] + d.importe
    alerta = None
    if queda < 0 and c['tipo'] == 'banco' and not c['sobregiro']:
        raise ErrorNegocio(409, 'SALDO', f"la cuenta {c['codigo']} tiene {c['moneda']} {c['saldo']} y no tiene sobregiro: el pago la dejaría en {c['moneda']} {queda}")
    if queda < 0 and c['tipo'] == 'caja':
        alerta = f"la caja {c['codigo']} cierra en negativo: {c['moneda']} {queda}"   # D-177: la caja no se bloquea, se alerta
    contable = eventos.habilitado(conn, 'contabilidad', d.fecha.isoformat())
    if contable and not c['cuenta_contable']:
        raise ErrorNegocio(422, 'DATOS', f"la cuenta {c['codigo']} no tiene su cuenta contable: asígnela para que el {tipo} tenga asiento")
    bn = repo.cuenta(conn, repo.cuenta_detracciones(conn)) if tipo == 'cobro' and detraccion else None
    if tipo == 'cobro' and detraccion and (bn is None or (contable and not bn['cuenta_contable'])):
        raise ErrorNegocio(422, 'DATOS', 'registre primero la cuenta de detracciones del Banco de la Nación, con su cuenta contable')
    i = repo.crear_movimiento(conn, 'COB' if tipo == 'cobro' else 'PAG', doc, {
        'tipo': tipo, 'concepto': concepto, 'cuenta_id': d.cuenta_id, 'fecha': d.fecha.isoformat(), 'importe': d.importe, 'detraccion': detraccion,
        'retencion': d.retencion, 'percepcion': percepcion, 'tipo_cambio': d.tipo_cambio, 'operacion': d.operacion})
    s = lambda v: format(v, 'f') if v else None
    datos = {k: v for k, v in {'banco': s(d.importe), 'cuenta_banco': c['cuenta_contable'], 'detraccion': s(detraccion),
                               'cuenta_detraccion': bn['cuenta_contable'] if bn else None, 'retencion': s(d.retencion), 'percepcion': s(percepcion),
                               'cancelado': s(total), 'documento_cancelado': doc['documento_id']}.items() if v is not None}
    nombre = {'cobro': 'Cobro', 'pago': 'Pago'}[tipo] + (' de la detracción' if concepto == 'detraccion' else '')
    evento = ('tesoreria.cobro_drawback' if doc['clase'] == 'drawback' else 'tesoreria.cobro') if tipo == 'cobro' else ('tesoreria.pago_honorarios' if doc['honorarios'] else {
        'comprobante': 'tesoreria.pago', 'remuneracion': 'tesoreria.pago_remuneracion', 'destajo': 'tesoreria.pago_destajo',
        'recibo_simple': 'tesoreria.pago_recibo', 'gratificacion': 'tesoreria.pago_gratificacion', 'cts': 'tesoreria.pago_cts'}[doc['clase']])
    _, r = eventos.publicar(conn, evento, i, {**datos, 'glosa': f"{nombre} {doc['comprobante']} · {doc['tercero']}"[:200]}, d.fecha.isoformat())
    if 'contabilidad' in r and r['contabilidad']['asiento_id'] is None:
        raise ErrorNegocio(409, 'SIN_ASIENTO', f'el {tipo} no genera asiento con la plantilla vigente')
    if tipo == 'pago' and d.retencion and doc['tipo_evento'] in RETENIBLE and not doc['detraccion']:
        # D-252: el pago con retención del IGV va a Ventas, que emite el comprobante de retención (sin leer las tablas de Tesorería). Las
        # operaciones sujetas a detracción están excluidas del régimen de retenciones (R.S. 037-2002/SUNAT, art. 5)
        eventos.publicar(conn, 'tesoreria.retencion_igv', i, {'retencion_igv': {
            'proveedor_id': doc['tercero_id'], 'tipo': RETENIBLE[doc['tipo_evento']], 'comprobante': doc['comprobante'], 'fecha_emision': doc['fecha'],
            'total': format(doc['total'], 'f'), 'moneda': doc['moneda'], 'pagado': format(d.importe + d.retencion, 'f'), 'fecha_pago': d.fecha.isoformat(),
            'retencion': format(d.retencion, 'f'), 'tipo_cambio': format(d.tipo_cambio, 'f') if d.tipo_cambio else None}}, d.fecha.isoformat(), solo=('ventas',))
    if percepcion:
        # D-255: el cobro con percepción va a Ventas, que emite el comprobante de percepción (sin leer las tablas de Tesorería)
        eventos.publicar(conn, 'tesoreria.percepcion_igv', i, {'percepcion_igv': {
            'cliente_id': doc['tercero_id'], 'tipo': PERCEPTIBLE[doc['tipo_evento']], 'comprobante': doc['comprobante'], 'fecha_emision': doc['fecha'],
            'total': format(doc['total'], 'f'), 'cobrado': format(d.importe - percepcion, 'f'), 'fecha_cobro': d.fecha.isoformat(),
            'percepcion': format(percepcion, 'f')}}, d.fecha.isoformat(), solo=('ventas',))
    return {**repo.movimiento(conn, i), 'asiento_id': r.get('contabilidad', {}).get('asiento_id'), 'documento': repo.documento(conn, d.documento_id), 'alerta': alerta}


@router.post('/cobros', status_code=201)
def registrar_cobro(d: Cobro, token: str = Depends(token_actual)):
    """Cobro de un comprobante de venta: lo que entra a la caja o banco, la detracción que el cliente depositó en nuestra cuenta del
    Banco de la Nación y la retención del IGV que nos hizo. Asiento: caja o banco, 107101 y 401141 contra 121201 a su valor en libros. Con
    percepción (D-255), el importe la incluye y va a 401132 (IGV - percepciones por pagar)."""
    with transaccion(token) as conn:
        return _registrar(conn, 'cobro', d, d.detraccion, 'cancelacion', d.percepcion)


@router.post('/pagos', status_code=201)
def registrar_pago(d: Pago, token: str = Depends(token_actual)):
    """Pago de un comprobante de compra (o el depósito de su detracción en la cuenta del proveedor del Banco de la Nación), con la
    retención del IGV si somos agentes. Asiento: 421201 (424101 si es recibo por honorarios) contra la caja o banco y 401141."""
    with transaccion(token) as conn:
        return _registrar(conn, 'pago', d, None, d.concepto)
