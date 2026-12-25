"""Ventas · comprobante de retención electrónico (D-252).

El agente de retención del IGV retiene el 3 % al pagar facturas y notas de débito de sus proveedores (R.S. 037-2002/SUNAT). Tesorería
registra el pago con su retención y lo informa por el evento tesoreria.retencion_igv; aquí se agrupan los pagos del mismo proveedor y la
misma fecha en un comprobante de retención (serie R###, tipo 20), se firma con el certificado de la empresa, se valida contra el esquema
UBL 2.0 Retention de SUNAT y se envía por sendBill: al servicio de otros comprobantes de SUNAT (la dirección de «Emisión electrónica» con
ol-ti-itemision-otroscpe-gem en lugar de ol-ti-itcpfegem) o a la misma dirección de la OSE. La retención ya tiene su asiento en el pago."""
import re

from fastapi import APIRouter, Depends, Path, Query
from fastapi.responses import Response
from pydantic import BaseModel, ConfigDict, Field

from app.comun.errores import ErrorNegocio
from app.comun.sesion import token_actual
from app.config import configuracion
from app.db import transaccion, valor
from app.ventas import repositorio as repo_ventas
from app.ventas import repositorio_cpe as repo_cpe
from app.ventas import repositorio_retencion as repo
from app.ventas.cpe import envio, esquema, firma, retencion

router = APIRouter(prefix='/api/ventas/retenciones', tags=['ventas'])
UUID_RE = r'^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$'
ENVIABLE = ('firmado', 'excepcion', 'error')


class RetencionNueva(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)
    serie: str = Field(pattern=r'^R[A-Z0-9]{3}$')
    pagos: list[str] = Field(min_length=1, max_length=100)
    observacion: str | None = Field(default=None, min_length=1, max_length=250, pattern=r'^[^<>&|]+$')

    def ids(self) -> list[str]:
        if any(not re.fullmatch(UUID_RE, x) for x in self.pagos):
            raise ErrorNegocio(422, 'DATOS', 'los pagos se indican por su identificador')
        if len(set(self.pagos)) != len(self.pagos):
            raise ErrorNegocio(422, 'DATOS', 'un pago está repetido')
        return self.pagos


def url_otros(url: str) -> str:
    """Servicio de otros comprobantes (retención y percepción) de SUNAT; con una OSE, la misma dirección."""
    return url.replace('ol-ti-itcpfegem', 'ol-ti-itemision-otroscpe-gem')


@router.get('/pagos')
def listar_pagos(pendientes: bool = True, token: str = Depends(token_actual)):
    """Pagos con retención que informó Tesorería; por defecto, los que aún no tienen comprobante de retención."""
    with transaccion(token) as conn:
        return repo.pagos(conn, pendientes)


@router.get('')
def listar(periodo: str = Query(pattern=r'^[0-9]{4}-(0[1-9]|1[0-2])$'), token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        return repo.retenciones(conn, periodo)


@router.post('', status_code=201)
def generar(d: RetencionNueva, token: str = Depends(token_actual)):
    """Genera, valida y firma el comprobante de retención de los pagos indicados; aún no se envía."""
    ids = d.ids()
    with transaccion(token) as conn:
        repo_ventas.exigir_permiso(conn)
        secretos = repo_cpe.usar_emisor(conn, configuracion().clave_cifrado)
        publico = repo_cpe.emisor(conn)
        if not secretos or not secretos['certificado']:
            raise ErrorNegocio(409, 'SIN_CERTIFICADO', 'registre el certificado digital de la empresa en «Emisión electrónica»')
        pagos = repo.pagos_de(conn, ids)
        if len(pagos) != len(ids):
            raise ErrorNegocio(404, 'NO_EXISTE', 'pago con retención inexistente')
        if any(x['retencion_id'] for x in pagos):
            raise ErrorNegocio(409, 'ESTADO', 'un pago ya tiene su comprobante de retención')
        if len({x['proveedor_id'] for x in pagos}) > 1:
            raise ErrorNegocio(422, 'DATOS', 'el comprobante de retención es de un solo proveedor')
        fecha = pagos[0]['fecha_pago']
        tasa = repo_cpe.tasa(conn, 'retencion_igv', 'general', fecha)
        if tasa is None:
            raise ErrorNegocio(422, 'DATOS', f'no hay tasa de retención del IGV vigente al {fecha}')
        hoy = valor(conn, "SELECT (now() AT TIME ZONE 'America/Lima')::date::text")
        numero = repo.correlativo(conn, d.serie)
        datos = {'serie': d.serie, 'numero': numero, 'fecha': fecha, 'tasa': tasa['tasa'], 'observacion': d.observacion,
                 'emisor': {'ruc': secretos['ruc'], 'razon_social': secretos['razon_social'], 'nombre_comercial': publico['nombre_comercial']},
                 'proveedor': repo.proveedor(conn, pagos[0]['proveedor_id']), 'pagos': pagos}
        fallas = retencion.errores(datos, hoy)
        if fallas:
            raise ErrorNegocio(422, 'DATOS', fallas[0])
        contenido, resumen = firma.firmar(retencion.construir(datos), secretos['certificado'])
        fallas = esquema.errores(contenido)
        if fallas:
            raise ErrorNegocio(422, 'ESQUEMA', f'el comprobante de retención no cumple el esquema UBL 2.0: {fallas[0]}')
        retenido, pagado = retencion.totales(datos)
        r = repo.crear(conn, {'serie': d.serie, 'numero': numero, 'fecha': fecha, 'proveedor_id': pagos[0]['proveedor_id'], 'tasa': tasa['tasa'],
                              'total_retenido': retenido, 'total_pagado': pagado, 'observacion': d.observacion,
                              'nombre': retencion.nombre(secretos['ruc'], d.serie, numero), 'xml': contenido, 'resumen': resumen}, ids)
        return repo.retencion(conn, r)


@router.get('/{retencion_id}')
def detalle(retencion_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        r = repo.retencion(conn, retencion_id)
    if r is None:
        raise ErrorNegocio(404, 'NO_EXISTE', 'comprobante de retención inexistente')
    return r


@router.get('/{retencion_id}/xml')
def descargar(retencion_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        x = repo.xml(conn, retencion_id)
    if x is None:
        raise ErrorNegocio(404, 'NO_EXISTE', 'comprobante de retención inexistente')
    return Response(bytes(x['xml']), media_type='application/xml', headers={'Content-Disposition': f'attachment; filename="{x["nombre"]}.xml"'})


@router.post('/{retencion_id}/enviar')
def enviar(retencion_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    """Envía el comprobante por sendBill y guarda la constancia. El envío ocurre fuera de la transacción."""
    with transaccion(token) as conn:
        repo_ventas.exigir_permiso(conn)
        x = repo.xml(conn, retencion_id)
        if x is None:
            raise ErrorNegocio(404, 'NO_EXISTE', 'comprobante de retención inexistente')
        if x['estado'] not in ENVIABLE:
            raise ErrorNegocio(409, 'ESTADO', f"el comprobante de retención está {x['estado']}: " + ('ya fue enviado' if x['estado'] in ('aceptado', 'observado')
                                                                                                   else 'ya no se reenvía'))
        s = repo_cpe.usar_emisor(conn, configuracion().clave_cifrado)
        if not s or not (s['url'] and s['usuario'] and s['clave']):
            raise ErrorNegocio(409, 'SIN_PROVEEDOR', 'registre la dirección, el usuario y la clave de SUNAT o de la OSE en «Emisión electrónica»')
    try:
        r = envio.enviar(url_otros(s['url']), f"{s['ruc']}{s['usuario']}", s['clave'], x['nombre'], bytes(x['xml']))
    except envio.ErrorEnvio as ex:
        r = {'estado': 'error', 'codigo': None, 'descripcion': str(ex)[:500], 'observaciones': [], 'cdr': None}
    with transaccion(token) as conn:
        repo.respuesta(conn, retencion_id, r)
        return repo.retencion(conn, retencion_id)
