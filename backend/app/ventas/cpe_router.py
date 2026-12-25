"""Ventas · emisión electrónica (D-194): comprobante en UBL 2.1 firmado con el certificado digital de la empresa y enviado a
SUNAT o a la OSE contratada por el servicio sendBill. La venta ya está registrada y confirmada (con su asiento); aquí se emite
su comprobante electrónico. Las ventas que vienen de la propuesta SIRE ya fueron emitidas en otro sistema y no se emiten.
La factura con detracción del transporte de carga (027) se emite con el tipo de operación 1004 y los datos del servicio (D-251)."""
import base64
import binascii
from decimal import Decimal

from fastapi import APIRouter, Body, Depends, Path
from fastapi.responses import Response
from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.comun.errores import ErrorNegocio
from app.comun.sesion import token_actual
from app.config import configuracion
from app.db import transaccion
from app.ventas import repositorio as repo_ventas
from app.ventas import repositorio_cpe as repo
from app.ventas import repositorio_guia as repo_guia
from app.ventas.cpe import envio, esquema, firma, ubl

router = APIRouter(prefix='/api/ventas', tags=['ventas'])
UUID_RE = r'^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$'
REGENERABLE = ('firmado', 'rechazado', 'excepcion', 'error')
ENVIABLE = ('firmado', 'excepcion', 'error')
MAX_PFX = 64 * 1024


class Emisor(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)
    establecimiento: str = Field(default='0000', pattern=r'^[0-9]{4}$')
    nombre_comercial: str | None = Field(default=None, min_length=1, max_length=150)
    cuenta_detracciones: str | None = Field(default=None, pattern=r'^[0-9-]{6,20}$')
    url: str | None = Field(default=None, max_length=300, pattern=r'^https://[A-Za-z0-9.-]+(:[0-9]{1,5})?(/[A-Za-z0-9._~/?=&%-]*)?$')
    usuario: str | None = Field(default=None, pattern=r'^[A-Za-z0-9]{3,30}$')
    clave: str | None = Field(default=None, min_length=4, max_length=100)
    certificado_pfx: str | None = Field(default=None, min_length=16, max_length=MAX_PFX * 2)   # .pfx/.p12 en base64
    certificado_clave: str | None = Field(default=None, min_length=1, max_length=100)

    @model_validator(mode='after')
    def coherente(self):
        if (self.certificado_pfx is None) != (self.certificado_clave is None):
            raise ValueError('el certificado .pfx va con su clave')
        return self


class Lugar(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)
    ubigeo: str = Field(pattern=r'^[0-9]{6}$')
    direccion: str = Field(min_length=3, max_length=200, pattern=r'^[^<>&|]+$')


class TransporteCarga(BaseModel):
    """Datos del servicio de transporte de carga para la factura 027 (tipo de operación 1004). Sin origen ni destino se toman la partida y
    la llegada de la guía del transportista indicada."""
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)
    guia_id: str | None = Field(default=None, pattern=UUID_RE)
    origen: Lugar | None = None
    destino: Lugar | None = None
    detalle: str = Field(min_length=3, max_length=500, pattern=r'^[^<>&|]+$')
    valor_carga_efectiva: Decimal = Field(gt=0, max_digits=14, decimal_places=2)
    valor_carga_util: Decimal = Field(gt=0, max_digits=14, decimal_places=2)


def _transporte(conn, v: dict, t: TransporteCarga | None) -> dict | None:
    if v['detraccion_codigo'] != '027':
        if t is not None:
            raise ErrorNegocio(422, 'DATOS', 'los datos del transporte de carga van solo con la detracción 027')
        return None
    if t is None:
        raise ErrorNegocio(422, 'DATOS', 'la factura del transporte de carga (027) se emite con los datos del servicio: origen, destino, detalle del viaje y valores referenciales')
    if v['detraccion_valor_referencial'] is None:
        raise ErrorNegocio(422, 'DATOS', 'registre en la venta el valor referencial del servicio de transporte: la factura 1004 lo informa')
    if len(v['lineas']) != 1:
        raise ErrorNegocio(422, 'DATOS', 'la factura del transporte de carga se emite con una sola línea: el servicio del viaje')
    origen, destino, numero = t.origen and t.origen.model_dump(), t.destino and t.destino.model_dump(), None
    if t.guia_id:
        g = repo_guia.guia(conn, t.guia_id)
        if g is None or g['tipo'] != '31':
            raise ErrorNegocio(404, 'NO_EXISTE', 'guía del transportista inexistente')
        if g['estado'] not in ('aceptado', 'observado'):
            raise ErrorNegocio(422, 'DATOS', f"la guía del transportista {g['guia']} está {g['estado']}: la factura se relaciona con una guía aceptada por SUNAT")
        origen = origen or {'ubigeo': g['partida_ubigeo'], 'direccion': g['partida_direccion'][:200]}
        destino = destino or {'ubigeo': g['llegada_ubigeo'], 'direccion': g['llegada_direccion'][:200]}
        numero = g['guia']
    if not origen or not destino:
        raise ErrorNegocio(422, 'DATOS', 'indique el origen y el destino del servicio, o la guía del transportista de donde se toman')
    return {'origen': origen, 'destino': destino, 'detalle': t.detalle, 'valor_referencial': v['detraccion_valor_referencial'],
            'valor_carga_efectiva': t.valor_carga_efectiva, 'valor_carga_util': t.valor_carga_util, 'guia': numero}


def _emisor(conn) -> dict:
    e = repo.emisor(conn)
    if e is None:
        return {'configurado': False, 'establecimiento': '0000', 'nombre_comercial': None, 'cuenta_detracciones': None, 'url': None, 'usuario': None,
                'certificado_titular': None, 'certificado_vence': None, 'actualizado_en': None}
    return {'configurado': True, **e}


@router.get('/cpe/emisor')
def emisor(token: str = Depends(token_actual)):
    """Datos del emisor sin secretos: nunca devuelve la clave ni el certificado."""
    with transaccion(token) as conn:
        return _emisor(conn)


@router.put('/cpe/emisor')
def guardar_emisor(d: Emisor, token: str = Depends(token_actual)):
    cert = {'certificado': None, 'titular': None, 'vence': None}
    if d.certificado_pfx:
        try:
            contenido = base64.b64decode(d.certificado_pfx, validate=True)
        except (binascii.Error, ValueError) as ex:
            raise ErrorNegocio(422, 'DATOS', 'el certificado debe venir en base64') from ex
        if len(contenido) > MAX_PFX:
            raise ErrorNegocio(422, 'DATOS', 'el certificado supera 64 KB: no es un .pfx de firma digital')
        try:
            c = firma.leer_pfx(contenido, d.certificado_clave)
        except firma.CertificadoInvalido as ex:
            raise ErrorNegocio(422, 'CERTIFICADO', str(ex)) from ex
        cert = {'certificado': c['pem'], 'titular': c['titular'], 'vence': c['vence'].isoformat()}
    with transaccion(token) as conn:
        repo.guardar_emisor(conn, {'establecimiento': d.establecimiento, 'nombre_comercial': d.nombre_comercial, 'cuenta_detracciones': d.cuenta_detracciones,
                                   'url': d.url, 'usuario': d.usuario, 'clave': d.clave, **cert}, configuracion().clave_cifrado)
        return _emisor(conn)


def _datos(conn, v: dict, e: dict, cuenta_detracciones: str | None, t: TransporteCarga | None = None) -> dict:
    """Arma los datos del comprobante y valida lo que SUNAT exige antes de firmar."""
    tipo = v['tipo']
    ref = None
    if tipo in ('07', '08'):
        ref = repo.comprobante(conn, v['referencia_id'])
    origen = ref['tipo'] if ref else tipo
    if not v['serie'].startswith('F' if origen == '01' else 'B'):
        raise ErrorNegocio(422, 'DATOS', f"la serie {v['serie']} no es electrónica: la factura y sus notas usan series que empiezan con F; la boleta y sus notas, con B")
    exporta = any(x['afectacion'] == '40' for x in v['lineas'])
    if origen == '01' and v['cliente_tipo_documento'] != '6' and not exporta:
        raise ErrorNegocio(422, 'DATOS', 'la factura exige que el cliente tenga RUC (salvo la exportación al cliente no domiciliado)')
    detraccion = None
    transporte = _transporte(conn, v, t)
    if v['detraccion_codigo']:
        if not cuenta_detracciones:
            raise ErrorNegocio(422, 'DATOS', 'la venta tiene detracción: registre la cuenta de detracciones del Banco de la Nación en «Emisión electrónica»')
        t = repo.tasa(conn, 'detraccion', v['detraccion_codigo'], v['fecha_emision'])
        detraccion = {'codigo': v['detraccion_codigo'], 'porcentaje': t['tasa'] * 100, 'importe': v['detraccion_importe'], 'cuenta': cuenta_detracciones}
    igv = repo_ventas.tasa(conn, 'igv', 'general', v['fecha_emision'])
    return {**{k: v[k] for k in ('tipo', 'serie', 'numero', 'fecha_emision', 'fecha_vencimiento', 'moneda', 'tipo_cambio', 'total', 'igv', 'base_gravada',
                                 'base_exonerada', 'base_inafecta', 'base_exportacion', 'lineas', 'motivo')},
            'tasa_igv': igv['tasa'], 'detraccion': detraccion, 'referencia': ref, 'transporte': transporte,
            'motivo_descripcion': repo.motivo(conn, 'cat09' if tipo == '07' else 'cat10', v['motivo']) if ref else None,
            'emisor': {'ruc': e['ruc'], 'razon_social': e['razon_social'], 'nombre_comercial': e['nombre_comercial'], 'establecimiento': e['establecimiento']},
            'cliente': {'tipo_documento': v['cliente_tipo_documento'], 'numero_documento': v['cliente_documento'], 'nombre': v['cliente_nombre']}}


@router.post('/{venta_id}/cpe', status_code=201)
def generar(venta_id: str = Path(pattern=UUID_RE), transporte: TransporteCarga | None = Body(default=None), token: str = Depends(token_actual)):
    """Genera el XML UBL 2.1, lo valida contra el esquema oficial y lo firma con el certificado de la empresa."""
    with transaccion(token) as conn:
        repo_ventas.exigir_permiso(conn)
        v = repo.venta(conn, venta_id)
        if v is None:
            raise ErrorNegocio(404, 'NO_EXISTE', 'venta inexistente')
        if v['estado'] != 'confirmado':
            raise ErrorNegocio(409, 'ESTADO', f"la venta está {v['estado']}: solo se emite una venta confirmada")
        if v['origen'] == 'sire':
            raise ErrorNegocio(409, 'ESTADO', 'la venta viene de la propuesta SIRE: ya fue emitida en otro sistema')
        previo = repo.cpe(conn, venta_id)
        if previo and previo['estado'] not in REGENERABLE:
            raise ErrorNegocio(409, 'ESTADO', f"el comprobante ya está {previo['estado']} por SUNAT: no se vuelve a generar")
        publico = repo.emisor(conn)
        secretos = repo.usar_emisor(conn, configuracion().clave_cifrado)
        if not publico or not secretos or not secretos['certificado']:
            raise ErrorNegocio(409, 'SIN_CERTIFICADO', 'registre el certificado digital de la empresa en «Emisión electrónica»')
        datos = _datos(conn, v, {**secretos, **publico}, publico['cuenta_detracciones'], transporte)
        nombre = ubl.nombre(secretos['ruc'], v['tipo'], v['serie'], v['numero'])
        contenido, resumen = firma.firmar(ubl.construir(datos), secretos['certificado'])
        fallas = esquema.errores(contenido)
        if fallas:
            raise ErrorNegocio(422, 'ESQUEMA', f'el comprobante no cumple el esquema UBL 2.1: {fallas[0]}')
        repo.guardar(conn, venta_id, nombre, contenido, resumen)
        return repo.cpe(conn, venta_id)


@router.get('/{venta_id}/cpe')
def estado(venta_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        c = repo.cpe(conn, venta_id)
        if c is None:
            raise ErrorNegocio(404, 'NO_EXISTE', 'la venta no tiene comprobante electrónico generado')
        return c


@router.get('/{venta_id}/cpe/xml')
def descargar(venta_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        c = repo.xml(conn, venta_id)
    if c is None:
        raise ErrorNegocio(404, 'NO_EXISTE', 'la venta no tiene comprobante electrónico generado')
    return Response(bytes(c['xml']), media_type='application/xml', headers={'Content-Disposition': f'attachment; filename="{c["nombre"]}.xml"'})


@router.post('/{venta_id}/cpe/enviar')
def enviar(venta_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    """Envía el XML firmado al proveedor registrado y guarda la constancia. El envío ocurre fuera de la transacción: lo que
    responda SUNAT o la OSE se registra aunque luego falle otra cosa."""
    with transaccion(token) as conn:
        repo_ventas.exigir_permiso(conn)
        c = repo.xml(conn, venta_id)
        if c is None:
            raise ErrorNegocio(404, 'NO_EXISTE', 'la venta no tiene comprobante electrónico generado')
        if c['estado'] not in ENVIABLE:
            raise ErrorNegocio(409, 'ESTADO', f"el comprobante está {c['estado']}: " + ('ya fue enviado' if c['estado'] in ('aceptado', 'observado')
                                                                                     else 'corrija la venta y vuelva a generarlo'))
        s = repo.usar_emisor(conn, configuracion().clave_cifrado)
        if not s or not (s['url'] and s['usuario'] and s['clave']):
            raise ErrorNegocio(409, 'SIN_PROVEEDOR', 'registre la dirección, el usuario y la clave de SUNAT o de la OSE en «Emisión electrónica»')
    try:
        r = envio.enviar(s['url'], f"{s['ruc']}{s['usuario']}", s['clave'], c['nombre'], bytes(c['xml']))
    except envio.ErrorEnvio as ex:
        r = {'estado': 'error', 'codigo': None, 'descripcion': str(ex)[:500], 'observaciones': [], 'cdr': None}
    with transaccion(token) as conn:
        repo.respuesta(conn, venta_id, r)
        return repo.cpe(conn, venta_id)
