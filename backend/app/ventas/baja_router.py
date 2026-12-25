"""Ventas · comunicación de baja de facturas y notas electrónicas (D-248).

1. Se genera y firma la comunicación (RA) con las facturas o notas de serie F aceptadas por SUNAT, emitidas el mismo día, dentro
   del plazo (sétimo día calendario desde el día siguiente al de la CDR; R.S. 097-2012/SUNAT, art. 14).
2. Se envía por sendSummary: SUNAT o la OSE devuelve un ticket.
3. Se consulta el ticket por getStatus hasta tener la CDR. Aceptada, cada comprobante se revierte en NEX.IA con un documento de
   baja (BJV) que publica su evento: Contabilidad registra el asiento espejo de la venta con su plantilla (D-213), Almacenes
   reingresa el bien al costo con que salió, Tesorería anula la cuenta por cobrar y Transporte resta el flete (D-013). La reversión
   lleva la fecha de la comunicación: en el mismo mes la venta queda en cero; si la venta es del mes anterior, se revierte en el
   mes de la baja (el kárdex no admite un reingreso con fecha anterior a sus movimientos posteriores).
La reversión corre aparte de la respuesta de SUNAT: si falla (p. ej. periodo cerrado), la baja queda aceptada y se reintenta con
«aplicar»."""
from fastapi import APIRouter, Depends, Path
from fastapi.responses import Response
from pydantic import BaseModel, ConfigDict, Field

from app.comun.errores import ErrorNegocio
from app.comun.sesion import token_actual
from app.config import configuracion
from app.db import transaccion
from app.plataforma import eventos
from app.ventas import calculo
from app.ventas import repositorio as repo_ventas
from app.ventas import repositorio_baja as repo
from app.ventas import repositorio_cpe as repo_cpe
from app.ventas.cpe import baja, envio, firma

router = APIRouter(prefix='/api/ventas/cpe/bajas', tags=['ventas'])
UUID_RE = r'^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$'
EVENTOS = {'01': 'ventas.baja_factura', '07': 'ventas.baja_nota_credito', '08': 'ventas.baja_nota_debito'}
NOMBRE = {'01': 'Factura', '07': 'Nota de crédito', '08': 'Nota de débito'}
DEVOLUCION = ('01', '06', '07')
ENVIABLE = ('firmado', 'excepcion', 'error')


class Documento(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)
    venta_id: str = Field(pattern=UUID_RE)
    motivo: str = Field(min_length=1, max_length=100, pattern=r'^[^<>&]+$')


class BajaNueva(BaseModel):
    model_config = ConfigDict(extra='forbid')
    documentos: list[Documento] = Field(min_length=1, max_length=100)


def _sin_proveedor(s: dict | None) -> None:
    if not s or not (s['url'] and s['usuario'] and s['clave']):
        raise ErrorNegocio(409, 'SIN_PROVEEDOR', 'registre la dirección, el usuario y la clave de SUNAT o de la OSE en «Emisión electrónica»')


@router.get('')
def listar(token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        return repo.bajas(conn)


@router.post('', status_code=201)
def generar(d: BajaNueva, token: str = Depends(token_actual)):
    """Genera, valida y firma la comunicación de baja; aún no se envía."""
    with transaccion(token) as conn:
        repo_ventas.exigir_permiso(conn)
        if len({x.venta_id for x in d.documentos}) != len(d.documentos):
            raise ErrorNegocio(422, 'DATOS', 'un comprobante va una sola vez en la comunicación')
        hoy = repo.hoy(conn)
        vs = []
        for x in d.documentos:
            v = repo.candidata(conn, x.venta_id)
            if v is None:
                raise ErrorNegocio(404, 'NO_EXISTE', 'venta inexistente')
            c = v['comprobante']
            if v['tipo'] not in baja.TIPOS or not v['serie'].startswith('F'):
                raise ErrorNegocio(422, 'DATOS', f'{c}: solo la factura y sus notas (serie F) se dan de baja con esta comunicación; la boleta va en el resumen diario')
            if v['cpe_estado'] not in ('aceptado', 'observado'):
                raise ErrorNegocio(409, 'ESTADO', f'{c}: solo se da de baja un comprobante aceptado por SUNAT o la OSE')
            if v['en_baja']:
                raise ErrorNegocio(409, 'ESTADO', f'{c} ya está en una comunicación de baja')
            if str(baja.limite(v['fecha_cdr'])) < hoy:
                raise ErrorNegocio(409, 'PLAZO', f"{c}: el plazo de la baja venció el {baja.limite(v['fecha_cdr']):%d/%m/%Y} (sétimo día desde la CDR): emita una nota de crédito")
            if v['con_notas']:
                raise ErrorNegocio(409, 'ESTADO', f'{c} tiene notas vinculadas: dé de baja primero sus notas')
            if v['exportacion']:
                raise ErrorNegocio(422, 'DATOS', f'{c}: la factura de exportación se corrige con nota de crédito (su embarque y la DAM ya la tienen)')
            if v['tipo'] == '07' and v['motivo'] in DEVOLUCION and v['mueve_almacen']:
                raise ErrorNegocio(422, 'DATOS', f'{c}: la nota de crédito por devolución movió el almacén; corríjala con otra nota')
            vs.append({**v, 'motivo_baja': x.motivo})
        if len({v['fecha_emision'] for v in vs}) > 1:
            raise ErrorNegocio(422, 'DATOS', 'una comunicación de baja agrupa comprobantes emitidos el mismo día')
        publico, secretos = repo_cpe.emisor(conn), repo_cpe.usar_emisor(conn, configuracion().clave_cifrado)
        if not publico or not secretos or not secretos['certificado']:
            raise ErrorNegocio(409, 'SIN_CERTIFICADO', 'registre el certificado digital de la empresa en «Emisión electrónica»')
        n = repo.correlativo(conn, hoy)
        datos = {'fecha_generacion': hoy, 'correlativo': n, 'fecha_referencia': vs[0]['fecha_emision'],
                 'emisor': {'ruc': secretos['ruc'], 'razon_social': secretos['razon_social']},
                 'lineas': [{'tipo': v['tipo'], 'serie': v['serie'], 'numero': v['numero'], 'motivo': v['motivo_baja']} for v in vs]}
        contenido, resumen = firma.firmar(baja.construir(datos), secretos['certificado'])
        fallas = baja.errores(contenido)
        if fallas:
            raise ErrorNegocio(422, 'ESQUEMA', f'la comunicación de baja no cumple la guía de SUNAT: {fallas[0]}')
        b = repo.crear(conn, {'fecha_generacion': hoy, 'correlativo': n, 'fecha_referencia': datos['fecha_referencia'],
                              'nombre': baja.nombre(secretos['ruc'], hoy, n), 'xml': contenido, 'resumen': resumen},
                       [{'venta_id': v['id'], 'motivo': v['motivo_baja']} for v in vs])
        return repo.baja(conn, b)


@router.get('/{baja_id}')
def detalle(baja_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        b = repo.baja(conn, baja_id)
    if b is None:
        raise ErrorNegocio(404, 'NO_EXISTE', 'comunicación de baja inexistente')
    return b


@router.get('/{baja_id}/xml')
def descargar(baja_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        x = repo.xml(conn, baja_id)
    if x is None:
        raise ErrorNegocio(404, 'NO_EXISTE', 'comunicación de baja inexistente')
    return Response(bytes(x['xml']), media_type='application/xml', headers={'Content-Disposition': f'attachment; filename="{x["nombre"]}.xml"'})


@router.post('/{baja_id}/enviar')
def enviar(baja_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    """Envía la comunicación por sendSummary y guarda el ticket. El envío ocurre fuera de la transacción."""
    with transaccion(token) as conn:
        repo_ventas.exigir_permiso(conn)
        x = repo.xml(conn, baja_id)
        if x is None:
            raise ErrorNegocio(404, 'NO_EXISTE', 'comunicación de baja inexistente')
        if x['estado'] not in ENVIABLE:
            raise ErrorNegocio(409, 'ESTADO', f"la comunicación está {x['estado']}: " + ('consulte su ticket' if x['estado'] == 'enviado' else 'ya no se envía'))
        s = repo_cpe.usar_emisor(conn, configuracion().clave_cifrado)
        _sin_proveedor(s)
    try:
        r = envio.enviar_resumen(s['url'], f"{s['ruc']}{s['usuario']}", s['clave'], x['nombre'], bytes(x['xml']))
    except envio.ErrorEnvio as ex:
        r = {'estado': 'error', 'codigo': None, 'descripcion': str(ex)[:500], 'ticket': None}
    with transaccion(token) as conn:
        repo.respuesta_envio(conn, baja_id, r)
        return repo.baja(conn, baja_id)


def _aplicar(conn, baja_id: str) -> None:
    """Revierte en NEX.IA cada comprobante de la comunicación aceptada con su documento de baja (BJV) y su evento."""
    for x in repo.por_aplicar(conn, baja_id):
        v = repo_ventas.venta(conn, x['venta_id'])
        tipo, comp = v['tipo'], f"{v['serie']}-{v['numero']}"
        lineas = repo_ventas.lineas_para_evento(conn, x['venta_id'])
        doc = repo.documento_baja(conn, v, x['fecha'])
        if doc is None:
            raise ErrorNegocio(409, 'CONFIGURACION', 'la empresa no tiene configurado el tipo de documento BJV (baja de comprobante)')
        signo = 1 if tipo == '07' else -1
        datos = {**calculo.datos_evento(tipo, v['motivo'], v, lineas), 'documento_referencia': x['venta_id'],
                 'glosa': f"Baja de {NOMBRE[tipo]} {comp} · {v['cliente_nombre']}"[:200],
                 'cartera': {'lado': 'cobrar', 'tercero_id': v['cliente_id'], 'comprobante': comp, 'fecha': v['fecha_emision'], 'vencimiento': None,
                             'moneda': v['moneda'], 'total': format(v['total'], 'f'), 'signo': signo, 'referencia_id': x['venta_id']}}
        if tipo == '01' and eventos.habilitado(conn, 'almacenes', x['fecha']):
            k = [{'linea': y['linea'], 'tipo': 'devolucion_venta', 'item_id': y['item_id'], 'cantidad': str(y['cantidad']), 'referencia_id': x['venta_id']}
                 for y in lineas if y['ubicacion_id']]
            if k:
                datos['kardex'] = k
        servicios = calculo.servicios(lineas, v['tipo_cambio'], signo)
        if servicios:
            datos['servicio'] = {'comprobante_id': doc, 'comprobante': comp, 'fecha': v['fecha_emision'], 'objetos': servicios}
        _, r = eventos.publicar(conn, EVENTOS[tipo], doc, datos, x['fecha'])
        if 'contabilidad' in r and r['contabilidad']['asiento_id'] is None:
            raise ErrorNegocio(409, 'SIN_ASIENTO', f'la baja de {comp} no genera asiento con la plantilla vigente')
        repo.marcar_linea(conn, baja_id, x['linea'], doc)
    repo.marcar_aplicada(conn, baja_id)


@router.post('/{baja_id}/consultar')
def consultar(baja_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    """Consulta el ticket por getStatus. Con la CDR de aceptación, revierte los comprobantes en NEX.IA."""
    with transaccion(token) as conn:
        repo_ventas.exigir_permiso(conn)
        x = repo.xml(conn, baja_id)
        if x is None:
            raise ErrorNegocio(404, 'NO_EXISTE', 'comunicación de baja inexistente')
        if x['estado'] != 'enviado':
            raise ErrorNegocio(409, 'ESTADO', f"la comunicación está {x['estado']}: solo se consulta la que está enviada")
        s = repo_cpe.usar_emisor(conn, configuracion().clave_cifrado)
        _sin_proveedor(s)
    try:
        r = envio.consultar_ticket(s['url'], f"{s['ruc']}{s['usuario']}", s['clave'], x['ticket'])
    except envio.ErrorEnvio as ex:
        raise ErrorNegocio(502, 'PROVEEDOR', f'no se pudo consultar el ticket: {str(ex)[:300]}') from ex
    with transaccion(token) as conn:
        repo.respuesta_estado(conn, baja_id, r)
    if r['estado'] in ('aceptado', 'observado'):
        with transaccion(token) as conn:
            _aplicar(conn, baja_id)
    with transaccion(token) as conn:
        return repo.baja(conn, baja_id)


@router.post('/{baja_id}/aplicar')
def aplicar(baja_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    """Reintenta la reversión en NEX.IA de una comunicación aceptada que no se pudo aplicar al consultarla."""
    with transaccion(token) as conn:
        repo_ventas.exigir_permiso(conn)
        x = repo.xml(conn, baja_id)
        if x is None:
            raise ErrorNegocio(404, 'NO_EXISTE', 'comunicación de baja inexistente')
        if x['estado'] not in ('aceptado', 'observado'):
            raise ErrorNegocio(409, 'ESTADO', f"la comunicación está {x['estado']}: solo se aplica la que SUNAT aceptó")
        if x['aplicada']:
            raise ErrorNegocio(409, 'ESTADO', 'la comunicación ya se aplicó')
        _aplicar(conn, baja_id)
        return repo.baja(conn, baja_id)
