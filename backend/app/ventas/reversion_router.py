"""Ventas · reversión de comprobantes de retención y de percepción electrónicos (D-255).

El comprobante de retención (20) o de percepción (40) emitido por error se revierte con el resumen diario de reversiones (RR-AAAAMMDD-n,
documento VoidedDocuments de SUNAT, R.S. 274-2015/SUNAT): agrupa comprobantes aceptados emitidos el mismo día, con el motivo de cada uno;
se envía por sendSummary al servicio de otros comprobantes (o a la OSE) hasta el sétimo día calendario desde que se informó la reversión
al receptor, y su ticket se consulta por getStatus. Con la constancia de aceptación, el comprobante queda revertido en NEX.IA y sus
pagos o cobros vuelven a estar pendientes de un nuevo comprobante. La retención y la percepción ya tienen su asiento en Tesorería: la
reversión no lo toca."""
from fastapi import APIRouter, Depends, Path
from fastapi.responses import Response
from pydantic import BaseModel, ConfigDict, Field

from app.comun.errores import ErrorNegocio
from app.comun.sesion import token_actual
from app.config import configuracion
from app.db import transaccion
from app.ventas import repositorio as repo_ventas
from app.ventas import repositorio_baja
from app.ventas import repositorio_cpe as repo_cpe
from app.ventas import repositorio_reversion as repo
from app.ventas.cpe import baja, envio, firma
from app.ventas.retencion_router import ENVIABLE, UUID_RE, url_otros

router = APIRouter(prefix='/api/ventas/reversiones', tags=['ventas'])
NOMBRE = {'20': 'comprobante de retención', '40': 'comprobante de percepción'}


class Comprobante(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)
    tipo: str = Field(pattern=r'^(20|40)$')
    comprobante_id: str = Field(pattern=UUID_RE)
    motivo: str = Field(min_length=1, max_length=100, pattern=r'^[^<>&]+$')


class ReversionNueva(BaseModel):
    model_config = ConfigDict(extra='forbid')
    comprobantes: list[Comprobante] = Field(min_length=1, max_length=100)


def _proveedor(conn) -> dict:
    s = repo_cpe.usar_emisor(conn, configuracion().clave_cifrado)
    if not s or not (s['url'] and s['usuario'] and s['clave']):
        raise ErrorNegocio(409, 'SIN_PROVEEDOR', 'registre la dirección, el usuario y la clave de SUNAT o de la OSE en «Emisión electrónica»')
    return s


@router.get('')
def listar(token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        return repo.reversiones(conn)


@router.post('', status_code=201)
def generar(d: ReversionNueva, token: str = Depends(token_actual)):
    """Genera, valida y firma el resumen de reversiones; aún no se envía."""
    with transaccion(token) as conn:
        repo_ventas.exigir_permiso(conn)
        if len({(x.tipo, x.comprobante_id) for x in d.comprobantes}) != len(d.comprobantes):
            raise ErrorNegocio(422, 'DATOS', 'un comprobante va una sola vez en el resumen')
        hoy = repositorio_baja.hoy(conn)
        cs = []
        for x in d.comprobantes:
            c = repo.candidata(conn, x.tipo, x.comprobante_id)
            if c is None:
                raise ErrorNegocio(404, 'NO_EXISTE', f'{NOMBRE[x.tipo]} inexistente')
            if c['estado'] not in ('aceptado', 'observado'):
                raise ErrorNegocio(409, 'ESTADO', f"{c['comprobante']}: solo se revierte un comprobante aceptado por SUNAT o la OSE (está {c['estado']})")
            if c['en_reversion']:
                raise ErrorNegocio(409, 'ESTADO', f"{c['comprobante']} ya está en un resumen de reversiones")
            cs.append({**c, 'tipo': x.tipo, 'motivo': x.motivo})
        if len({c['fecha'] for c in cs}) > 1:
            raise ErrorNegocio(422, 'DATOS', 'un resumen de reversiones agrupa comprobantes emitidos el mismo día')
        secretos = repo_cpe.usar_emisor(conn, configuracion().clave_cifrado)
        if not secretos or not secretos['certificado']:
            raise ErrorNegocio(409, 'SIN_CERTIFICADO', 'registre el certificado digital de la empresa en «Emisión electrónica»')
        n = repo.correlativo(conn, hoy)
        datos = {'prefijo': 'RR', 'fecha_generacion': hoy, 'correlativo': n, 'fecha_referencia': cs[0]['fecha'],
                 'emisor': {'ruc': secretos['ruc'], 'razon_social': secretos['razon_social']},
                 'lineas': [{'tipo': c['tipo'], 'serie': c['serie'], 'numero': c['numero'], 'motivo': c['motivo']} for c in cs]}
        contenido, resumen = firma.firmar(baja.construir(datos), secretos['certificado'])
        fallas = baja.errores(contenido, 'RR')
        if fallas:
            raise ErrorNegocio(422, 'ESQUEMA', f'el resumen de reversiones no cumple la guía de SUNAT: {fallas[0]}')
        r = repo.crear(conn, {'fecha_generacion': hoy, 'correlativo': n, 'fecha_referencia': datos['fecha_referencia'],
                              'nombre': baja.nombre(secretos['ruc'], hoy, n, 'RR'), 'xml': contenido, 'resumen': resumen}, cs)
        return repo.reversion(conn, r)


@router.get('/{reversion_id}')
def detalle(reversion_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        r = repo.reversion(conn, reversion_id)
    if r is None:
        raise ErrorNegocio(404, 'NO_EXISTE', 'resumen de reversiones inexistente')
    return r


@router.get('/{reversion_id}/xml')
def descargar(reversion_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        x = repo.xml(conn, reversion_id)
    if x is None:
        raise ErrorNegocio(404, 'NO_EXISTE', 'resumen de reversiones inexistente')
    return Response(bytes(x['xml']), media_type='application/xml', headers={'Content-Disposition': f'attachment; filename="{x["nombre"]}.xml"'})


@router.post('/{reversion_id}/enviar')
def enviar(reversion_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    """Envía el resumen por sendSummary y guarda el ticket. El envío ocurre fuera de la transacción."""
    with transaccion(token) as conn:
        repo_ventas.exigir_permiso(conn)
        x = repo.xml(conn, reversion_id)
        if x is None:
            raise ErrorNegocio(404, 'NO_EXISTE', 'resumen de reversiones inexistente')
        if x['estado'] not in ENVIABLE:
            raise ErrorNegocio(409, 'ESTADO', f"el resumen está {x['estado']}: " + ('consulte su ticket' if x['estado'] == 'enviado' else 'ya no se envía'))
        s = _proveedor(conn)
    try:
        r = envio.enviar_resumen(url_otros(s['url']), f"{s['ruc']}{s['usuario']}", s['clave'], x['nombre'], bytes(x['xml']))
    except envio.ErrorEnvio as ex:
        r = {'estado': 'error', 'codigo': None, 'descripcion': str(ex)[:500], 'ticket': None}
    with transaccion(token) as conn:
        repo.respuesta_envio(conn, reversion_id, r)
        return repo.reversion(conn, reversion_id)


@router.post('/{reversion_id}/consultar')
def consultar(reversion_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    """Consulta el ticket por getStatus. Con la constancia de aceptación, revierte los comprobantes en NEX.IA."""
    with transaccion(token) as conn:
        repo_ventas.exigir_permiso(conn)
        x = repo.xml(conn, reversion_id)
        if x is None:
            raise ErrorNegocio(404, 'NO_EXISTE', 'resumen de reversiones inexistente')
        if x['estado'] != 'enviado':
            raise ErrorNegocio(409, 'ESTADO', f"el resumen está {x['estado']}: solo se consulta el que está enviado")
        s = _proveedor(conn)
    try:
        r = envio.consultar_ticket(url_otros(s['url']), f"{s['ruc']}{s['usuario']}", s['clave'], x['ticket'])
    except envio.ErrorEnvio as ex:
        raise ErrorNegocio(502, 'PROVEEDOR', f'no se pudo consultar el ticket: {str(ex)[:300]}') from ex
    with transaccion(token) as conn:
        repo.respuesta_estado(conn, reversion_id, r)
        if r['estado'] in ('aceptado', 'observado') and not x['aplicada']:
            repo.aplicar(conn, reversion_id)
        return repo.reversion(conn, reversion_id)


@router.post('/{reversion_id}/aplicar')
def aplicar(reversion_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    """Revierte en NEX.IA los comprobantes de un resumen aceptado que no se aplicó al consultarlo."""
    with transaccion(token) as conn:
        repo_ventas.exigir_permiso(conn)
        x = repo.xml(conn, reversion_id)
        if x is None:
            raise ErrorNegocio(404, 'NO_EXISTE', 'resumen de reversiones inexistente')
        if x['estado'] not in ('aceptado', 'observado'):
            raise ErrorNegocio(409, 'ESTADO', f"el resumen está {x['estado']}: solo se aplica el que SUNAT aceptó")
        if x['aplicada']:
            raise ErrorNegocio(409, 'ESTADO', 'el resumen ya se aplicó')
        repo.aplicar(conn, reversion_id)
        return repo.reversion(conn, reversion_id)
