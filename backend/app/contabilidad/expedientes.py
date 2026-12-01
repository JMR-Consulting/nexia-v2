"""Contabilidad · control tributario, bloque T.1 (D-146): expediente de sustento por comprobante y paquete digital para SUNAT.

Cada comprobante de compra o de venta junta su sustento (OC, guías de remisión del remitente y del transportista, contrato, conformidad,
correos, XML, constancias de pago y de detracción). Se busca por número del comprobante, RUC, razón social o número del sustento, y se
descarga en un ZIP por periodo o por la lista de comprobantes que pide SUNAT, con un índice en Excel de lo que tiene y lo que falta."""
import hashlib
import io
import zipfile
from datetime import date
from typing import Literal
from urllib.parse import quote

from fastapi import APIRouter, Depends, File, Form, Path, Query, UploadFile
from fastapi.responses import Response
from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.comun import exportar
from app.comun.errores import ErrorNegocio
from app.comun.exportar import Reporte
from app.comun.sesion import token_actual
from app.contabilidad import archivos
from app.contabilidad import repositorio_expedientes as repo
from app.db import transaccion
from app.plataforma import eventos

router = APIRouter(prefix='/api/contabilidad/expedientes', tags=['contabilidad'])
UUID_RE = r'^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$'
PERIODO_RE = r'^[0-9]{4}-(0[1-9]|1[0-2])$'
MAXIMO = 10 * 1024 * 1024
PAQUETE_MAXIMO = 300 * 1024 * 1024
Clase = Literal['orden_compra', 'guia_remitente', 'guia_transportista', 'contrato', 'cotizacion', 'conformidad', 'correo', 'comprobante_xml',
                'constancia_pago', 'detraccion', 'otro']
NOMBRE_CLASE = {'orden_compra': 'Orden de compra', 'guia_remitente': 'Guía de remisión remitente', 'guia_transportista': 'Guía de remisión transportista',
                'contrato': 'Contrato', 'cotizacion': 'Cotización', 'conformidad': 'Conformidad del servicio', 'correo': 'Correo',
                'comprobante_xml': 'XML del comprobante', 'constancia_pago': 'Constancia de pago', 'detraccion': 'Constancia de detracción', 'otro': 'Otro'}
NOMBRE_TIPO = {'01': 'Factura', '02': 'Recibo por honorarios', '03': 'Boleta', '07': 'Nota de crédito', '08': 'Nota de débito'}


class Estricto(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)


class Referencia(Estricto):
    ruc: str = Field(pattern=r'^(10|15|17|20)[0-9]{9}$')
    comprobante: str = Field(pattern=r'^[A-Z0-9]{1,4}-[0-9]{1,10}$')


class Paquete(Estricto):
    periodo: str | None = Field(default=None, pattern=PERIODO_RE)
    lado: Literal['compra', 'venta'] | None = None
    comprobantes: list[Referencia] | None = Field(default=None, min_length=1, max_length=500)

    @model_validator(mode='after')
    def uno(self):
        if (self.periodo is None) == (self.comprobantes is None):
            raise ValueError('indique el periodo o la lista de comprobantes, uno de los dos')
        return self


class Regla(Estricto):
    lado: Literal['compra', 'venta']
    tipo: Literal['01', '02', '03', '07', '08']
    clase: Clase


class Exigidos(Estricto):
    reglas: list[Regla] = Field(max_length=110)

    @model_validator(mode='after')
    def sin_repetir(self):
        claves = [(r.lado, r.tipo, r.clase) for r in self.reglas]
        if len(set(claves)) < len(claves):
            raise ValueError('regla repetida')
        return self


def _abrir(conn) -> None:
    if not eventos.habilitado(conn, 'contabilidad', date.today().isoformat()):
        raise ErrorNegocio(403, 'MODULO', 'la empresa no tiene contratado el módulo Contabilidad')


def _expediente(conn, documento_id: str) -> dict:
    c = repo.comprobante(conn, documento_id)
    if c is None:
        raise ErrorNegocio(404, 'NO_EXISTE', 'comprobante inexistente')
    return {**c, 'archivos': repo.sustentos(conn, documento_id)}


@router.get('')
def buscar(periodo: str | None = Query(default=None, pattern=PERIODO_RE), lado: Literal['compra', 'venta'] | None = None,
           buscar: str | None = Query(default=None, min_length=2, max_length=60), incompletos: bool = False, limite: int = Query(default=200, ge=1, le=1000),
           token: str = Depends(token_actual)):
    """Comprobantes con cuántos sustentos tienen y qué les falta según lo exigido para su tipo."""
    with transaccion(token) as conn:
        _abrir(conn)
        return repo.comprobantes(conn, periodo, lado, buscar, incompletos, limite)


@router.get('/exigidos')
def ver_exigidos(token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        _abrir(conn)
        return repo.exigidos(conn)


@router.put('/exigidos')
def cambiar_exigidos(d: Exigidos, token: str = Depends(token_actual)):
    """Lo que debe tener el expediente de cada tipo de comprobante de compra y de venta."""
    with transaccion(token) as conn:
        _abrir(conn)
        repo.exigir_permiso(conn)
        repo.reemplazar_exigidos(conn, [r.model_dump() for r in d.reglas])
        return repo.exigidos(conn)


class RubrosSinGuia(Estricto):
    rubros: list[str] = Field(max_length=200)

    @model_validator(mode='after')
    def mayusculas(self):
        self.rubros = [r.upper() for r in self.rubros]
        if any(not r or len(r) > 20 for r in self.rubros):
            raise ValueError('código de rubro inválido')
        if len(set(self.rubros)) < len(self.rubros):
            raise ValueError('rubro repetido')
        return self


@router.get('/rubros-sin-guia')
def ver_rubros_sin_guia(token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        _abrir(conn)
        return repo.rubros_sin_guia(conn)


@router.put('/rubros-sin-guia')
def cambiar_rubros_sin_guia(d: RubrosSinGuia, token: str = Depends(token_actual)):
    """D-157 (P-83): rubros de servicios (transporte, mantenimiento…) cuyo comprobante no lleva guía de remisión del remitente. Si todas las
    líneas del comprobante son de estos rubros, la guía no se cuenta como faltante; en los demás, su falta queda como alerta del expediente."""
    with transaccion(token) as conn:
        _abrir(conn)
        repo.exigir_permiso(conn)
        ids = repo.rubros_por_codigo(conn, d.rubros)
        if faltan := [r for r in d.rubros if r not in ids]:
            raise ErrorNegocio(422, 'DATOS', f"rubro inexistente: {', '.join(faltan)}")
        repo.reemplazar_rubros_sin_guia(conn, list(ids.values()))
        return repo.rubros_sin_guia(conn)


@router.get('/{documento_id}')
def ver(documento_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        _abrir(conn)
        return _expediente(conn, documento_id)


@router.post('/{documento_id}/sustentos', status_code=201)
async def adjuntar(documento_id: str = Path(pattern=UUID_RE), archivo: UploadFile = File(), clase: Clase = Form(),
                   numero: str | None = Form(default=None, min_length=1, max_length=40, pattern=r'^[A-Za-z0-9][A-Za-z0-9 ./_-]*$'),
                   fecha: date | None = Form(default=None), descripcion: str | None = Form(default=None, min_length=1, max_length=300),
                   token: str = Depends(token_actual)):
    """PDF, JPEG, PNG, XML, correo .eml o .msg de hasta 10 MB. Si el mismo archivo ya ampara otro comprobante, se reutiliza."""
    contenido = await archivo.read(MAXIMO + 1)
    if not contenido or len(contenido) > MAXIMO:
        raise ErrorNegocio(422, 'DATOS', 'el archivo va de 1 byte a 10 MB')
    nombre = archivos.limpiar(archivo.filename)
    mime = archivos.tipo(contenido, nombre)
    if mime is None:
        raise ErrorNegocio(422, 'DATOS', 'solo se aceptan PDF, JPEG, PNG, XML y correos (.eml o .msg)')
    huella = hashlib.sha256(contenido).hexdigest()
    with transaccion(token) as conn:
        _abrir(conn)
        repo.exigir_permiso(conn)
        _expediente(conn, documento_id)
        archivo_id = repo.archivo_por_huella(conn, huella)
        if archivo_id and (previo := repo.sustento_con_archivo(conn, documento_id, archivo_id)):
            raise ErrorNegocio(409, 'DUPLICADO', f'ese archivo ya está en el expediente como {NOMBRE_CLASE[previo].lower()}')
        archivo_id = archivo_id or repo.guardar_archivo(conn, nombre, mime, contenido, huella)
        repo.agregar(conn, documento_id, archivo_id, {'clase': clase, 'numero': numero.upper() if numero else None,
                                                      'fecha': fecha.isoformat() if fecha else None, 'descripcion': descripcion.strip() if descripcion else None})
        return _expediente(conn, documento_id)


@router.get('/{documento_id}/sustentos/{sustento_id}')
def descargar(documento_id: str = Path(pattern=UUID_RE), sustento_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        _abrir(conn)
        a = repo.contenido(conn, documento_id, sustento_id)
        if a is None:
            raise ErrorNegocio(404, 'NO_EXISTE', 'sustento inexistente')
    return Response(content=bytes(a['contenido']), media_type=a['mime'],
                    headers={'Content-Disposition': f"attachment; filename*=UTF-8''{quote(a['nombre'])}", 'X-Content-Type-Options': 'nosniff'})


@router.delete('/{documento_id}/sustentos/{sustento_id}', status_code=204)
def quitar(documento_id: str = Path(pattern=UUID_RE), sustento_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        _abrir(conn)
        repo.exigir_permiso(conn)
        if not repo.quitar(conn, documento_id, sustento_id):
            raise ErrorNegocio(404, 'NO_EXISTE', 'sustento inexistente')
    return Response(status_code=204)


def _carpeta(c: dict) -> str:
    return f"{c['periodo']}_{c['lado']}_{c['tipo']}_{c['comprobante']}_{c['ruc']}"


@router.post('/paquete')
def paquete(d: Paquete, token: str = Depends(token_actual)):
    """ZIP con una carpeta por comprobante y sus sustentos, más INDICE.xlsx: qué comprobante es, de qué periodo, qué sustento tiene,
    qué le falta y, si se pidió una lista, qué comprobantes no están registrados."""
    with transaccion(token) as conn:
        _abrir(conn)
        repo.exigir_permiso(conn)
        no_registrados: list[str] = []
        if d.periodo:
            lista = repo.del_periodo(conn, d.periodo, d.lado)
        else:
            lista, vistos = [], set()
            for r in d.comprobantes:
                c = repo.por_numero(conn, r.ruc, r.comprobante)
                if c is None:
                    no_registrados.append(f'{r.ruc} {r.comprobante}')
                elif c['id'] not in vistos:
                    vistos.add(c['id']); lista.append(c)
        if not lista:
            raise ErrorNegocio(404, 'NO_EXISTE', 'no hay comprobantes registrados para el paquete')
        ids = [c['id'] for c in lista]
        if repo.bytes_del_paquete(conn, ids) > PAQUETE_MAXIMO:
            raise ErrorNegocio(409, 'PAQUETE_GRANDE', 'el paquete pasa de 300 MB: pídalo por compras y ventas por separado o por lista de comprobantes')
        e = repo.empresa_actual(conn)
        numeros: dict[str, list[str]] = {}
        for x in repo.numeros_de_sustento(conn, ids):
            numeros.setdefault(x['documento'], []).append(NOMBRE_CLASE[x['clase']] + (f" {x['numero']}" if x['numero'] else ''))
        salida = io.BytesIO()
        with zipfile.ZipFile(salida, 'w', zipfile.ZIP_DEFLATED) as z:
            carpeta = {c['id']: _carpeta(c) for c in lista}
            orden = {i: n for n, i in enumerate(ids)}
            contador: dict[str, int] = {}
            for a in sorted(repo.archivos_del_paquete(conn, ids), key=lambda a: orden[a['documento']]):   # estable: conserva clase y hora
                contador[a['documento']] = n = contador.get(a['documento'], 0) + 1
                z.writestr(f"{carpeta[a['documento']]}/{n:03d}_{a['clase']}{'_' + archivos.limpiar(a['numero']) if a['numero'] else ''}_{a['nombre']}",
                           bytes(a['contenido']))
            filas = [{**c, 'tipo': NOMBRE_TIPO[c['tipo']], 'carpeta': carpeta[c['id']], 'sustento': '; '.join(numeros.get(c['id'], [])),
                      'faltantes': ', '.join(NOMBRE_CLASE[x] for x in c['faltantes'])} for c in lista]
            detalle = f'Periodo {d.periodo}' if d.periodo else f'{len(d.comprobantes)} comprobantes solicitados'
            notas = [f'Comprobantes sin sustento completo: {sum(1 for c in lista if c["faltantes"])} de {len(lista)}.']
            if no_registrados:
                notas.append('No registrados en NEX.IA: ' + '; '.join(no_registrados))
            z.writestr('INDICE.xlsx', exportar.xlsx(Reporte(
                'Expediente de sustento de comprobantes', 'indice', e['razon_social'], e['ruc'], detalle,
                [('periodo', 'Periodo', 'texto'), ('lado', 'Compra o venta', 'texto'), ('tipo', 'Tipo', 'texto'), ('comprobante', 'Comprobante', 'texto'),
                 ('ruc', 'RUC', 'texto'), ('tercero', 'Razón social', 'texto'), ('fecha', 'Emisión', 'texto'), ('moneda', 'Moneda', 'texto'),
                 ('total', 'Total', 'importe'), ('estado', 'Estado', 'texto'), ('sustento', 'Sustento', 'texto'), ('faltantes', 'Falta', 'texto'),
                 ('carpeta', 'Carpeta', 'texto')], filas, notas=notas)))
    nombre = f"expediente_{e['ruc']}_{d.periodo or 'seleccion'}{'_' + d.lado if d.lado else ''}.zip"
    return Response(content=salida.getvalue(), media_type='application/zip',
                    headers={'Content-Disposition': f'attachment; filename="{nombre}"', 'X-Content-Type-Options': 'nosniff', 'Cache-Control': 'no-store'})
