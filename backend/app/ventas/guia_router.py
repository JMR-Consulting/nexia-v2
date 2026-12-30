"""Ventas · guía de remisión electrónica remitente (D-250).

1. Se genera y firma la guía con el certificado de la empresa (serie T###, correlativo propio), se valida contra el esquema UBL 2.1
   DespatchAdvice y las reglas de la guía de elaboración de la GRE; la fecha y la hora son las del momento en Lima.
2. Se envía por la plataforma nueva GRE de SUNAT: token con las credenciales de API (client_id y client_secret del menú SOL) y el
   usuario SOL de «Emisión electrónica», y envío del ZIP con su hash: SUNAT devuelve un ticket.
3. Se consulta el ticket hasta la CDR. Aceptada, el documento GRR publica la guía para el cruce de Contabilidad con los comprobantes
   de venta (D-223), sin leer sus tablas (D-013). La guía sustenta el traslado solo con la CDR de aceptación.
4. Guía del transportista (D-251, tipo 31, serie V###): la emite la empresa de transporte por el servicio que presta, con remitente y
   destinatario (terceros), vehículo, conductor, quién paga el flete y los documentos relacionados; se envía y consulta igual. No se
   publica a Contabilidad: el cruce de guías con comprobantes es del remitente. D-268: hasta dos vehículos y dos conductores secundarios y,
   en el transporte subcontratado, la empresa que subcontrata, que también puede pagar el flete."""
from datetime import date
from decimal import Decimal
from typing import Literal

from fastapi import APIRouter, Depends, Path, Query
from fastapi.responses import Response
from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.comun.errores import ErrorNegocio
from app.comun.sesion import token_actual
from app.config import configuracion
from app.contabilidad.ple_validacion import TABLA_6
from app.db import transaccion
from app.plataforma import eventos
from app.ventas import repositorio as repo_ventas
from app.ventas import repositorio_cpe as repo_cpe
from app.ventas import repositorio_guia as repo
from app.ventas.cpe import envio_gre, esquema, firma, guia

router = APIRouter(prefix='/api/ventas/guias', tags=['ventas'])
UUID_RE = r'^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$'
URL_RE = r'^https://[A-Za-z0-9.-]+(:[0-9]{1,5})?(/[A-Za-z0-9._~/-]*)?$'
TEXTO = r'^[^<>&|]+$'
URL_TOKEN = 'https://api-seguridad.sunat.gob.pe/v1/clientessol'
URL_API = 'https://api-cpe.sunat.gob.pe/v1'
ENVIABLE = ('firmado', 'excepcion', 'error')


class Credencial(BaseModel):
    model_config = ConfigDict(extra='forbid')
    client_id: str = Field(pattern=r'^[0-9A-Za-z-]{8,64}$')
    client_secret: str | None = Field(default=None, min_length=8, max_length=200)
    url_token: str = Field(default=URL_TOKEN, pattern=URL_RE, max_length=300)
    url_api: str = Field(default=URL_API, pattern=URL_RE, max_length=300)


class Punto(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)
    ubigeo: str = Field(pattern=r'^[0-9]{6}$')
    direccion: str = Field(min_length=3, max_length=500, pattern=TEXTO)
    establecimiento: str | None = Field(default=None, pattern=r'^[0-9]{4}$')


class Transportista(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)
    ruc: str = Field(pattern=r'^(10|15|17|20)[0-9]{9}$')
    nombre: str = Field(min_length=2, max_length=250, pattern=TEXTO)
    mtc: str | None = Field(default=None, pattern=r'^[0-9A-Z-]{1,20}$')


class Conductor(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)
    tipo: Literal['1', '4', '7', 'A']
    numero: str = Field(pattern=r'^[0-9A-Z]{8,15}$')
    nombres: str = Field(min_length=2, max_length=250, pattern=TEXTO)
    apellidos: str = Field(min_length=2, max_length=250, pattern=TEXTO)
    licencia: str = Field(pattern=r'^[0-9A-Z]{9,10}$')


class Linea(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)
    item_id: str = Field(pattern=UUID_RE)
    cantidad: Decimal = Field(gt=0, max_digits=18, decimal_places=6)
    descripcion: str | None = Field(default=None, min_length=1, max_length=500, pattern=TEXTO)


class GuiaNueva(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)
    serie: str = Field(pattern=r'^T[A-Z0-9]{3}$')
    motivo: Literal['01', '02', '03', '04', '05', '06', '07', '08', '09', '13', '14', '17', '18', '19']
    descripcion_motivo: str | None = Field(default=None, min_length=1, max_length=100, pattern=TEXTO)
    destinatario_id: str | None = Field(default=None, pattern=UUID_RE)
    venta_id: str | None = Field(default=None, pattern=UUID_RE)
    peso_bruto: Decimal = Field(gt=0, max_digits=14, decimal_places=3)
    unidad_peso: Literal['KGM', 'TNE'] = 'KGM'
    modalidad: Literal['01', '02']
    fecha_traslado: date
    transportista: Transportista | None = None
    conductor: Conductor | None = None
    placa: str | None = Field(default=None, pattern=r'^[A-Z0-9]{6,8}$')
    partida: Punto
    llegada: Punto
    observacion: str | None = Field(default=None, max_length=250, pattern=TEXTO)
    lineas: list[Linea] = Field(min_length=1, max_length=999)

    @field_validator('placa', mode='before')
    @classmethod
    def _placa(cls, v):
        return v.replace('-', '').upper().strip() if isinstance(v, str) else v


class Documento(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)
    tipo: Literal['01', '03', '04', '09', '12', '31', '48', '49', '50', '52', '80', '81']
    numero: str = Field(pattern=r'^[0-9A-Z-]{1,30}$')
    emisor_ruc: str | None = Field(default=None, pattern=r'^(10|15|17|20)[0-9]{9}$')


class Bien(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)
    descripcion: str = Field(min_length=1, max_length=500, pattern=TEXTO)
    cantidad: Decimal = Field(gt=0, max_digits=18, decimal_places=6)
    unidad: str = Field(pattern=r'^[A-Z0-9]{1,3}$')


class Vehiculo(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)
    placa: str = Field(pattern=r'^[A-Z0-9]{6,8}$')
    tuce: str | None = Field(default=None, pattern=r'^[0-9A-Z-]{1,15}$')

    @field_validator('placa', mode='before')
    @classmethod
    def _placa(cls, v):
        return v.replace('-', '').upper().strip() if isinstance(v, str) else v


class GuiaTransportista(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)
    serie: str = Field(pattern=r'^V[A-Z0-9]{3}$')
    remitente_id: str = Field(pattern=UUID_RE)
    destinatario_id: str = Field(pattern=UUID_RE)
    pagador: Literal['remitente', 'tercero', 'subcontratador']
    pagador_id: str | None = Field(default=None, pattern=UUID_RE)
    subcontratador_id: str | None = Field(default=None, pattern=UUID_RE)
    registro_mtc: str | None = Field(default=None, pattern=r'^[0-9A-Z-]{1,20}$')
    peso_bruto: Decimal = Field(gt=0, max_digits=14, decimal_places=3)
    unidad_peso: Literal['KGM', 'TNE'] = 'KGM'
    fecha_traslado: date
    placa: str = Field(pattern=r'^[A-Z0-9]{6,8}$')
    tuce: str | None = Field(default=None, pattern=r'^[0-9A-Z-]{1,15}$')
    vehiculos_secundarios: list[Vehiculo] = Field(default=[], max_length=2)
    conductor: Conductor
    conductores_secundarios: list[Conductor] = Field(default=[], max_length=2)
    partida: Punto
    llegada: Punto
    indicadores: list[Literal['TrasladoTotal', 'RetornoVehiculoEnvaseVacio', 'RetornoVehiculoVacio', 'TransbordoProgramado', 'TrasporteSubcontratado']] = Field(
        default=[], max_length=5)
    documentos: list[Documento] = Field(min_length=1, max_length=20)
    observacion: str | None = Field(default=None, max_length=250, pattern=TEXTO)
    lineas: list[Bien] = Field(min_length=1, max_length=999)

    @field_validator('placa', mode='before')
    @classmethod
    def _placa(cls, v):
        return v.replace('-', '').upper().strip() if isinstance(v, str) else v


@router.get('/credenciales')
def credenciales(token: str = Depends(token_actual)):
    """Credenciales de API de SUNAT sin el client_secret."""
    with transaccion(token) as conn:
        c = repo.credencial(conn)
    return {'configurado': c is not None, **(c or {'client_id': None, 'url_token': URL_TOKEN, 'url_api': URL_API, 'actualizado_en': None})}


@router.put('/credenciales')
def guardar_credenciales(d: Credencial, token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        repo.guardar_credencial(conn, d.model_dump(), configuracion().clave_cifrado)
        c = repo.credencial(conn)
    return {'configurado': True, **c}


@router.get('')
def listar(periodo: str = Query(pattern=r'^[0-9]{4}-(0[1-9]|1[0-2])$'), token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        return repo.guias(conn, periodo)


@router.post('', status_code=201)
def generar(d: GuiaNueva, token: str = Depends(token_actual)):
    """Genera, valida y firma la guía; aún no se envía."""
    with transaccion(token) as conn:
        repo_ventas.exigir_permiso(conn)
        momento = repo.ahora(conn)
        secretos = repo_cpe.usar_emisor(conn, configuracion().clave_cifrado)
        if not secretos or not secretos['certificado']:
            raise ErrorNegocio(409, 'SIN_CERTIFICADO', 'registre el certificado digital de la empresa en «Emisión electrónica»')
        emisor = {'ruc': secretos['ruc'], 'razon_social': secretos['razon_social']}
        if d.motivo == '04':
            if d.destinatario_id:
                raise ErrorNegocio(422, 'DATOS', 'en el traslado entre establecimientos (04) el destinatario es la propia empresa: no indique destinatario')
            destinatario = {'tipo': '6', 'numero': emisor['ruc'], 'nombre': emisor['razon_social']}
        else:
            if not d.destinatario_id:
                raise ErrorNegocio(422, 'DATOS', 'indique el destinatario de los bienes')
            destinatario = repo.tercero(conn, d.destinatario_id)
            if destinatario is None:
                raise ErrorNegocio(404, 'NO_EXISTE', 'destinatario inexistente')
        relacionado = None
        if d.venta_id:
            v = repo.venta(conn, d.venta_id)
            if v is None:
                raise ErrorNegocio(404, 'NO_EXISTE', 'venta inexistente')
            if v['estado'] != 'confirmado' or v['tipo'] not in ('01', '03'):
                raise ErrorNegocio(422, 'DATOS', 'el comprobante relacionado debe ser una factura o boleta confirmada')
            if d.motivo in ('01', '14') and v['cliente_id'] != d.destinatario_id:
                raise ErrorNegocio(422, 'DATOS', 'en la venta el destinatario es el cliente del comprobante relacionado')
            relacionado = {'tipo': v['tipo'], 'comprobante': f"{v['serie']}-{v['numero']}", 'ruc': emisor['ruc']}
        if d.modalidad == '01' and (not d.transportista or d.conductor or d.placa):
            raise ErrorNegocio(422, 'DATOS', 'el transporte público (01) lleva el transportista, sin conductor ni placa')
        if d.modalidad == '02' and (d.transportista or not d.conductor or not d.placa):
            raise ErrorNegocio(422, 'DATOS', 'el transporte privado (02) lleva el conductor y la placa del vehículo, sin transportista')
        bienes = repo.items(conn, [x.item_id for x in d.lineas])
        lineas = []
        for x in d.lineas:
            b = bienes.get(x.item_id)
            if b is None:
                raise ErrorNegocio(404, 'NO_EXISTE', 'ítem inexistente')
            if b['unidad'] not in TABLA_6:
                raise ErrorNegocio(422, 'DATOS', f"la unidad «{b['unidad']}» del ítem {b['codigo']} no es un código de la tabla de unidades de SUNAT")
            lineas.append({'item_id': x.item_id, 'descripcion': x.descripcion or b['descripcion'], 'cantidad': x.cantidad, 'unidad': b['unidad'], 'codigo': b['codigo']})
        numero = repo.correlativo(conn, d.serie)
        datos = {'serie': d.serie, 'numero': numero, 'fecha_emision': momento['fecha'], 'hora_emision': momento['hora'], 'motivo': d.motivo,
                 'descripcion_motivo': d.descripcion_motivo, 'observacion': d.observacion, 'emisor': emisor, 'destinatario': destinatario,
                 'relacionado': relacionado, 'peso_bruto': d.peso_bruto, 'unidad_peso': d.unidad_peso, 'modalidad': d.modalidad,
                 'fecha_traslado': d.fecha_traslado.isoformat(), 'transportista': d.transportista.model_dump() if d.transportista else None,
                 'conductor': d.conductor.model_dump() if d.conductor else None, 'placa': d.placa, 'partida': d.partida.model_dump(),
                 'llegada': d.llegada.model_dump(), 'lineas': lineas}
        fallas = guia.errores(datos, momento['fecha'])
        if fallas:
            raise ErrorNegocio(422, 'DATOS', fallas[0])
        contenido, resumen = firma.firmar(guia.construir(datos), secretos['certificado'])
        fallas = esquema.errores(contenido)
        if fallas:
            raise ErrorNegocio(422, 'ESQUEMA', f'la guía no cumple el esquema UBL 2.1: {fallas[0]}')
        t, c = d.transportista, d.conductor
        g = repo.crear(conn, {'serie': d.serie, 'numero': numero, 'fecha_emision': momento['fecha'], 'hora_emision': momento['hora'], 'motivo': d.motivo,
                              'descripcion_motivo': d.descripcion_motivo, 'destinatario_id': d.destinatario_id, 'venta_id': d.venta_id,
                              'peso_bruto': d.peso_bruto, 'unidad_peso': d.unidad_peso, 'modalidad': d.modalidad, 'fecha_traslado': datos['fecha_traslado'],
                              'transportista_ruc': t and t.ruc, 'transportista_nombre': t and t.nombre, 'transportista_mtc': t and t.mtc, 'placa': d.placa,
                              'conductor_tipo': c and c.tipo, 'conductor_numero': c and c.numero, 'conductor_nombres': c and c.nombres,
                              'conductor_apellidos': c and c.apellidos, 'conductor_licencia': c and c.licencia,
                              'partida_ubigeo': d.partida.ubigeo, 'partida_direccion': d.partida.direccion, 'partida_establecimiento': d.partida.establecimiento,
                              'llegada_ubigeo': d.llegada.ubigeo, 'llegada_direccion': d.llegada.direccion, 'llegada_establecimiento': d.llegada.establecimiento,
                              'observacion': d.observacion, 'nombre': guia.nombre(emisor['ruc'], d.serie, numero), 'xml': contenido, 'resumen': resumen},
                       [{k: x[k] for k in ('item_id', 'descripcion', 'cantidad', 'unidad')} for x in lineas])
        return repo.guia(conn, g)


@router.post('/transportista', status_code=201)
def generar_transportista(d: GuiaTransportista, token: str = Depends(token_actual)):
    """Genera, valida y firma la guía del transportista; aún no se envía."""
    with transaccion(token) as conn:
        repo_ventas.exigir_permiso(conn)
        momento = repo.ahora(conn)
        secretos = repo_cpe.usar_emisor(conn, configuracion().clave_cifrado)
        if not secretos or not secretos['certificado']:
            raise ErrorNegocio(409, 'SIN_CERTIFICADO', 'registre el certificado digital de la empresa en «Emisión electrónica»')
        emisor = {'ruc': secretos['ruc'], 'razon_social': secretos['razon_social']}
        partes = {}
        for rol, tid in (('remitente', d.remitente_id), ('destinatario', d.destinatario_id), ('pagador', d.pagador_id), ('subcontratador', d.subcontratador_id)):
            if tid:
                partes[rol] = repo.tercero(conn, tid)
                if partes[rol] is None:
                    raise ErrorNegocio(404, 'NO_EXISTE', f'{rol} inexistente')
        if (d.pagador == 'tercero') != bool(d.pagador_id):
            raise ErrorNegocio(422, 'DATOS', 'indique el tercero que paga el flete solo cuando paga un tercero')
        lineas = []
        for x in d.lineas:
            if x.unidad not in TABLA_6:
                raise ErrorNegocio(422, 'DATOS', f'la unidad «{x.unidad}» no es un código de la tabla de unidades de SUNAT')
            lineas.append({'descripcion': x.descripcion, 'cantidad': x.cantidad, 'unidad': x.unidad, 'codigo': None})
        documentos = [x.model_dump() for x in d.documentos]
        numero = repo.correlativo(conn, d.serie)
        datos = {'tipo': '31', 'serie': d.serie, 'numero': numero, 'fecha_emision': momento['fecha'], 'hora_emision': momento['hora'],
                 'observacion': d.observacion, 'emisor': emisor, 'remitente': partes['remitente'], 'destinatario': partes['destinatario'],
                 'pagador': d.pagador, 'pagador_tercero': partes.get('pagador'), 'subcontratador': partes.get('subcontratador'), 'mtc': d.registro_mtc, 'peso_bruto': d.peso_bruto,
                 'unidad_peso': d.unidad_peso, 'fecha_traslado': d.fecha_traslado.isoformat(), 'placa': d.placa, 'tuce': d.tuce,
                 'conductor': d.conductor.model_dump(), 'partida': d.partida.model_dump(), 'llegada': d.llegada.model_dump(),
                 'indicadores': list(d.indicadores), 'documentos': documentos, 'lineas': lineas,
                 'vehiculos_secundarios': [x.model_dump() for x in d.vehiculos_secundarios], 'conductores_secundarios': [x.model_dump() for x in d.conductores_secundarios]}
        fallas = guia.errores_transportista(datos, momento['fecha'])
        if fallas:
            raise ErrorNegocio(422, 'DATOS', fallas[0])
        contenido, resumen = firma.firmar(guia.construir(datos), secretos['certificado'])
        fallas = esquema.errores(contenido)
        if fallas:
            raise ErrorNegocio(422, 'ESQUEMA', f'la guía no cumple el esquema UBL 2.1: {fallas[0]}')
        c = d.conductor
        g = repo.crear(conn, {'tipo': '31', 'serie': d.serie, 'numero': numero, 'fecha_emision': momento['fecha'], 'hora_emision': momento['hora'],
                              'remitente_id': d.remitente_id, 'destinatario_id': d.destinatario_id, 'pagador': d.pagador, 'pagador_id': d.pagador_id,
                              'peso_bruto': d.peso_bruto, 'unidad_peso': d.unidad_peso, 'fecha_traslado': datos['fecha_traslado'], 'transportista_mtc': d.registro_mtc,
                              'placa': d.placa, 'tuce': d.tuce, 'conductor_tipo': c.tipo, 'conductor_numero': c.numero, 'conductor_nombres': c.nombres,
                              'conductor_apellidos': c.apellidos, 'conductor_licencia': c.licencia, 'indicadores': list(d.indicadores),
                              'partida_ubigeo': d.partida.ubigeo, 'partida_direccion': d.partida.direccion, 'partida_establecimiento': d.partida.establecimiento,
                              'llegada_ubigeo': d.llegada.ubigeo, 'llegada_direccion': d.llegada.direccion, 'llegada_establecimiento': d.llegada.establecimiento,
                              'observacion': d.observacion, 'nombre': guia.nombre(emisor['ruc'], d.serie, numero, '31'), 'xml': contenido, 'resumen': resumen,
                              'subcontratador_id': d.subcontratador_id},
                       lineas, documentos, datos['vehiculos_secundarios'], datos['conductores_secundarios'])
        return repo.guia(conn, g)


@router.get('/{guia_id}')
def detalle(guia_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        g = repo.guia(conn, guia_id)
    if g is None:
        raise ErrorNegocio(404, 'NO_EXISTE', 'guía inexistente')
    return g


@router.get('/{guia_id}/xml')
def descargar(guia_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        x = repo.xml(conn, guia_id)
    if x is None:
        raise ErrorNegocio(404, 'NO_EXISTE', 'guía inexistente')
    return Response(bytes(x['xml']), media_type='application/xml', headers={'Content-Disposition': f'attachment; filename="{x["nombre"]}.xml"'})


def _credenciales(conn) -> tuple[dict, dict]:
    s = repo_cpe.usar_emisor(conn, configuracion().clave_cifrado)
    c = repo.usar_credencial(conn, configuracion().clave_cifrado)
    if not s or not (s['usuario'] and s['clave']) or not c:
        raise ErrorNegocio(409, 'SIN_PROVEEDOR', 'registre el usuario y la clave SOL en «Emisión electrónica» y las credenciales de API de SUNAT de la guía')
    return s, c


def _token(s: dict, c: dict) -> str:
    return envio_gre.token(c['url_token'], c['client_id'], c['client_secret'], f"{s['ruc']}{s['usuario']}", s['clave'])


@router.post('/{guia_id}/enviar')
def enviar(guia_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    """Envía la guía a SUNAT y guarda el ticket. El envío ocurre fuera de la transacción."""
    with transaccion(token) as conn:
        repo_ventas.exigir_permiso(conn)
        x = repo.xml(conn, guia_id)
        if x is None:
            raise ErrorNegocio(404, 'NO_EXISTE', 'guía inexistente')
        if x['estado'] not in ENVIABLE:
            raise ErrorNegocio(409, 'ESTADO', f"la guía está {x['estado']}: " + ('consulte su ticket' if x['estado'] == 'enviado' else 'ya no se envía'))
        s, c = _credenciales(conn)
    try:
        r = envio_gre.enviar(c['url_api'], _token(s, c), x['nombre'], bytes(x['xml']))
    except envio_gre.ErrorEnvio as ex:
        r = {'estado': 'error', 'ticket': None, 'codigo': None, 'descripcion': str(ex)[:500]}
    with transaccion(token) as conn:
        repo.respuesta_envio(conn, guia_id, r)
        return repo.guia(conn, guia_id)


@router.post('/{guia_id}/consultar')
def consultar(guia_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    """Consulta el ticket. Con la CDR de aceptación, publica la guía para el cruce de Contabilidad."""
    with transaccion(token) as conn:
        repo_ventas.exigir_permiso(conn)
        x = repo.xml(conn, guia_id)
        if x is None:
            raise ErrorNegocio(404, 'NO_EXISTE', 'guía inexistente')
        if x['estado'] != 'enviado':
            raise ErrorNegocio(409, 'ESTADO', f"la guía está {x['estado']}: solo se consulta la que está enviada")
        s, c = _credenciales(conn)
    try:
        r = envio_gre.consultar(c['url_api'], _token(s, c), x['ticket'])
    except envio_gre.ErrorEnvio as ex:
        raise ErrorNegocio(502, 'PROVEEDOR', f'no se pudo consultar el ticket: {str(ex)[:300]}') from ex
    with transaccion(token) as conn:
        repo.respuesta_estado(conn, guia_id, r)
        if r['estado'] in ('aceptado', 'observado') and x['tipo'] == '09':
            publicar(conn, guia_id, x)
        return repo.guia(conn, guia_id)


def publicar(conn, guia_id: str, x: dict) -> None:
    """Documento GRR con la guía aceptada: Contabilidad la registra para cruzarla con los comprobantes de venta (D-223)."""
    doc = repo.documento_guia(conn, x['fecha'])
    if doc is None:
        raise ErrorNegocio(409, 'CONFIGURACION', 'la empresa no tiene configurado el tipo de documento GRR (guía de remisión remitente)')
    eventos.publicar(conn, 'ventas.guia_remision', doc, {'guia': x['guia'], 'fecha': x['fecha'], 'motivo': x['motivo'], 'destinatario': x['destinatario'],
                                                          'nombre': x['destinatario_nombre'][:120]}, x['fecha'], solo=('contabilidad',))
    repo.marcar_documento(conn, guia_id, doc)
