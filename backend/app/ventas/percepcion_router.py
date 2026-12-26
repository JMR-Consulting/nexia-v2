"""Ventas · comprobante de percepción electrónico (D-255).

El agente de percepción del IGV cobra al cliente, además del comprobante, la percepción (Ley 29173; catálogo 22: 2 % en la venta interna,
1 % en combustible, 0.5 % si el cliente es agente de percepción). Tesorería registra el cobro con su percepción (401132) y lo informa por
el evento tesoreria.percepcion_igv; aquí se agrupan los cobros del mismo cliente y la misma fecha en un comprobante de percepción (serie
P###, tipo 40), se firma, se valida contra el esquema UBL 2.0 Perception de SUNAT y se envía por sendBill al servicio de otros
comprobantes de SUNAT o a la OSE, como el de retención (D-252)."""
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
from app.ventas import repositorio_percepcion as repo
from app.ventas.cpe import envio, esquema, firma, percepcion
from app.ventas.retencion_router import ENVIABLE, UUID_RE, url_otros

router = APIRouter(prefix='/api/ventas/percepciones', tags=['ventas'])


class PercepcionNueva(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)
    serie: str = Field(pattern=r'^P[A-Z0-9]{3}$')
    regimen: str = Field(pattern=r'^0[1-3]$')
    cobros: list[str] = Field(min_length=1, max_length=100)
    observacion: str | None = Field(default=None, min_length=1, max_length=250, pattern=r'^[^<>&|]+$')

    def ids(self) -> list[str]:
        if any(not re.fullmatch(UUID_RE, x) for x in self.cobros):
            raise ErrorNegocio(422, 'DATOS', 'los cobros se indican por su identificador')
        if len(set(self.cobros)) != len(self.cobros):
            raise ErrorNegocio(422, 'DATOS', 'un cobro está repetido')
        return self.cobros


@router.get('/cobros')
def listar_cobros(pendientes: bool = True, token: str = Depends(token_actual)):
    """Cobros con percepción que informó Tesorería; por defecto, los que aún no tienen comprobante de percepción."""
    with transaccion(token) as conn:
        return repo.cobros(conn, pendientes)


@router.get('')
def listar(periodo: str = Query(pattern=r'^[0-9]{4}-(0[1-9]|1[0-2])$'), token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        return repo.percepciones(conn, periodo)


@router.post('', status_code=201)
def generar(d: PercepcionNueva, token: str = Depends(token_actual)):
    """Genera, valida y firma el comprobante de percepción de los cobros indicados; aún no se envía."""
    ids = d.ids()
    with transaccion(token) as conn:
        repo_ventas.exigir_permiso(conn)
        secretos = repo_cpe.usar_emisor(conn, configuracion().clave_cifrado)
        publico = repo_cpe.emisor(conn)
        if not secretos or not secretos['certificado']:
            raise ErrorNegocio(409, 'SIN_CERTIFICADO', 'registre el certificado digital de la empresa en «Emisión electrónica»')
        cobros = repo.cobros_de(conn, ids)
        if len(cobros) != len(ids):
            raise ErrorNegocio(404, 'NO_EXISTE', 'cobro con percepción inexistente')
        if any(x['percepcion_id'] for x in cobros):
            raise ErrorNegocio(409, 'ESTADO', 'un cobro ya tiene su comprobante de percepción')
        if len({x['cliente_id'] for x in cobros}) > 1:
            raise ErrorNegocio(422, 'DATOS', 'el comprobante de percepción es de un solo cliente')
        fecha = cobros[0]['fecha_cobro']
        tasa = repo_cpe.tasa(conn, 'percepcion', percepcion.REGIMENES[d.regimen], fecha)
        if tasa is None:
            raise ErrorNegocio(422, 'DATOS', f'no hay tasa de percepción vigente al {fecha} para el régimen {d.regimen}')
        hoy = valor(conn, "SELECT (now() AT TIME ZONE 'America/Lima')::date::text")
        numero = repo.correlativo(conn, d.serie)
        datos = {'serie': d.serie, 'numero': numero, 'fecha': fecha, 'regimen': d.regimen, 'tasa': tasa['tasa'], 'observacion': d.observacion,
                 'emisor': {'ruc': secretos['ruc'], 'razon_social': secretos['razon_social'], 'nombre_comercial': publico['nombre_comercial']},
                 'cliente': repo.cliente(conn, cobros[0]['cliente_id']), 'cobros': cobros}
        fallas = percepcion.errores(datos, hoy)
        if fallas:
            raise ErrorNegocio(422, 'DATOS', fallas[0])
        contenido, resumen = firma.firmar(percepcion.construir(datos), secretos['certificado'])
        fallas = esquema.errores(contenido)
        if fallas:
            raise ErrorNegocio(422, 'ESQUEMA', f'el comprobante de percepción no cumple el esquema UBL 2.0: {fallas[0]}')
        percibido, cobrado = percepcion.totales(datos)
        r = repo.crear(conn, {'serie': d.serie, 'numero': numero, 'fecha': fecha, 'cliente_id': cobros[0]['cliente_id'], 'regimen': d.regimen,
                              'tasa': tasa['tasa'], 'total_percibido': percibido, 'total_cobrado': cobrado, 'observacion': d.observacion,
                              'nombre': percepcion.nombre(secretos['ruc'], d.serie, numero), 'xml': contenido, 'resumen': resumen}, ids)
        return repo.percepcion(conn, r)


@router.get('/{percepcion_id}')
def detalle(percepcion_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        r = repo.percepcion(conn, percepcion_id)
    if r is None:
        raise ErrorNegocio(404, 'NO_EXISTE', 'comprobante de percepción inexistente')
    return r


@router.get('/{percepcion_id}/xml')
def descargar(percepcion_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        x = repo.xml(conn, percepcion_id)
    if x is None:
        raise ErrorNegocio(404, 'NO_EXISTE', 'comprobante de percepción inexistente')
    return Response(bytes(x['xml']), media_type='application/xml', headers={'Content-Disposition': f'attachment; filename="{x["nombre"]}.xml"'})


@router.post('/{percepcion_id}/enviar')
def enviar(percepcion_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    """Envía el comprobante por sendBill y guarda la constancia. El envío ocurre fuera de la transacción."""
    with transaccion(token) as conn:
        repo_ventas.exigir_permiso(conn)
        x = repo.xml(conn, percepcion_id)
        if x is None:
            raise ErrorNegocio(404, 'NO_EXISTE', 'comprobante de percepción inexistente')
        if x['estado'] not in ENVIABLE:
            raise ErrorNegocio(409, 'ESTADO', f"el comprobante de percepción está {x['estado']}: " + ('ya fue enviado' if x['estado'] in ('aceptado', 'observado')
                                                                                                     else 'ya no se reenvía'))
        s = repo_cpe.usar_emisor(conn, configuracion().clave_cifrado)
        if not s or not (s['url'] and s['usuario'] and s['clave']):
            raise ErrorNegocio(409, 'SIN_PROVEEDOR', 'registre la dirección, el usuario y la clave de SUNAT o de la OSE en «Emisión electrónica»')
    try:
        r = envio.enviar(url_otros(s['url']), f"{s['ruc']}{s['usuario']}", s['clave'], x['nombre'], bytes(x['xml']))
    except envio.ErrorEnvio as ex:
        r = {'estado': 'error', 'codigo': None, 'descripcion': str(ex)[:500], 'observaciones': [], 'cdr': None}
    with transaccion(token) as conn:
        repo.respuesta(conn, percepcion_id, r)
        return repo.percepcion(conn, percepcion_id)
