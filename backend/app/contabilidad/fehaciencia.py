"""Expediente de fehaciencia e informe preliminar de la auditoría preventiva (D-267), sobre el análisis de los libros del PLE (D-262).
Por cada proveedor observado en el Registro de Compras, los ocho documentos que hay que reunir antes de que llegue el requerimiento, marcados
como archivados y guardados por contribuyente (el RUC de los libros analizados). El informe preliminar arma, con el resultado del análisis
que la pantalla ya tiene y con el expediente guardado, el texto para revisar, completar y firmar. Funciones puras salvo los endpoints."""
from datetime import date
from decimal import Decimal
from typing import Literal

from fastapi import APIRouter, Depends, Path
from pydantic import BaseModel, ConfigDict, Field

from app.comun.errores import ErrorNegocio
from app.comun.sesion import token_actual
from app.contabilidad import repositorio_fehaciencia as repo
from app.db import transaccion
from app.plataforma import eventos

router = APIRouter(prefix='/api/contabilidad/auditoria', tags=['contabilidad'])
RUC_RE = r'^[0-9]{11}$'
DOCUMENTOS = {'comprobante': 'Comprobante de pago y su registro', 'orden': 'Orden de compra o de servicio',
              'contrato': 'Contrato o cotización aceptada', 'guia': 'Guía de remisión (remitente y transportista)',
              'almacen': 'Ingreso a almacén o kárdex', 'pago': 'Medio de pago bancarizado',
              'coordinacion': 'Correos o mensajes de coordinación', 'prestacion': 'Evidencia de la prestación (fotos, informes, fichas de producción)'}
ESTADO = {'verde': 'verde', 'ambar': 'ámbar', 'rojo': 'rojo', 'sin_datos': 'sin datos'}
RECOMENDACION = {
    'prov': 'Completar el expediente de fehaciencia de los proveedores observados antes de cualquier requerimiento.',
    'ban': 'Sustentar uno por uno los abonos sin venta identificada; formalizar los préstamos de socios con contrato de fecha cierta.',
    'cuadre': 'Cuadrar el Diario con el Mayor en los periodos observados y rectificar los libros antes de una fiscalización.',
    'nc': 'Pedir al agente de aduana la rectificación de las DAM de las notas de crédito de exportación pendientes.',
    'banc': 'Pagar todo desde S/ 2,000 o US$ 500 con medio de pago bancarizado y registrarlo en el Registro de Compras.',
    'vd': 'Conciliar el Registro de Ventas con la cuenta 70 en los meses que difieren.'}


def _abrir(conn) -> None:
    if not eventos.habilitado(conn, 'contabilidad', date.today().isoformat()):
        raise ErrorNegocio(403, 'MODULO', 'la empresa no tiene contratado el módulo Contabilidad')


def _proveedor(x: dict) -> dict:
    return {'ruc': x['ruc'], 'proveedor': x['proveedor'], 'archivados': [d for d in DOCUMENTOS if d in x['archivados']],
            'faltan': [d for d in DOCUMENTOS if d not in x['archivados']]}


@router.get('/fehaciencia/{contribuyente}')
def ver_expediente(contribuyente: str = Path(pattern=RUC_RE), token: str = Depends(token_actual)):
    """Los documentos archivados y los que faltan por proveedor del contribuyente; la lista de documentos va con su nombre."""
    with transaccion(token) as conn:
        _abrir(conn)
        return {'documentos': [{'codigo': k, 'nombre': v} for k, v in DOCUMENTOS.items()],
                'proveedores': [_proveedor(x) for x in repo.expediente(conn, contribuyente)]}


class Marca(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)
    archivado: bool
    proveedor: str | None = Field(default=None, min_length=1, max_length=200)


@router.put('/fehaciencia/{contribuyente}/{ruc}/{documento}')
def marcar(d: Marca, contribuyente: str = Path(pattern=RUC_RE), ruc: str = Path(pattern=RUC_RE),
           documento: Literal['comprobante', 'orden', 'contrato', 'guia', 'almacen', 'pago', 'coordinacion', 'prestacion'] = Path(),
           token: str = Depends(token_actual)):
    """Marca o desmarca un documento del expediente del proveedor; devuelve cómo queda su expediente."""
    with transaccion(token) as conn:
        _abrir(conn)
        repo.exigir_permiso(conn)
        repo.marcar(conn, contribuyente, ruc, documento, d.archivado, d.proveedor)
        return next(_proveedor(x) for x in repo.expediente(conn, contribuyente) if x['ruc'] == ruc)


# ---- informe preliminar ----
class RevisionInforme(BaseModel):
    model_config = ConfigDict(extra='ignore', str_strip_whitespace=True)
    id: Literal['cuadre', 'banc', 'prov', 'nc', 'vd', 'ban']
    titulo: str = Field(min_length=1, max_length=80)
    estado: Literal['verde', 'ambar', 'rojo']
    resumen: str = Field(min_length=1, max_length=300)
    exposicion: Decimal = Field(ge=0, max_digits=16, decimal_places=2)
    nota: str = Field(default='', max_length=300)


class Observado(BaseModel):
    model_config = ConfigDict(extra='ignore', str_strip_whitespace=True)
    ruc: str = Field(pattern=RUC_RE)
    proveedor: str = Field(default='', max_length=200)
    senales: list[str] = Field(default=[], max_length=5)


class Informe(BaseModel):
    model_config = ConfigDict(extra='forbid')
    contribuyente: str = Field(pattern=RUC_RE)
    periodos: list[str] = Field(max_length=36)
    semaforo: Literal['verde', 'ambar', 'rojo', 'sin_datos']
    rojos: int = Field(ge=0, le=6)
    ambar: int = Field(ge=0, le=6)
    exposicion: Decimal = Field(ge=0, max_digits=16, decimal_places=2)
    revisiones: list[RevisionInforme] = Field(max_length=6)
    observados: list[Observado] = Field(default=[], max_length=300)


def soles(x: Decimal) -> str:
    return f'S/ {x:,.0f}'


def _periodo(p: str) -> str:
    return f'{p[4:6]}/{p[:4]}' if len(p) == 6 and p.isdigit() else p


def informe(d: Informe, expediente: list[dict], nombre: str, empresa: str) -> str:
    """Texto del informe preliminar: resultado, hallazgos, proveedores con su expediente pendiente, recomendaciones y firma."""
    archivados = {x['ruc']: set(x['archivados']) for x in expediente}
    hallazgos = [f"{i}. {r.titulo} [{ESTADO[r.estado]}]: {r.resumen}" + (f'. Exposición: {soles(r.exposicion)}' if r.exposicion else f'. {r.nota}' if r.nota else '')
                 for i, r in enumerate(d.revisiones, 1)]
    partes = ['INFORME PRELIMINAR DE AUDITORÍA TRIBUTARIA PREVENTIVA', f'Contribuyente: RUC {d.contribuyente}',
              'Libros analizados: ' + (', '.join(_periodo(p) for p in d.periodos) or 'sin periodo identificado'), '',
              f"Resultado: {ESTADO[d.semaforo].upper()} ({d.rojos} {'revisión' if d.rojos == 1 else 'revisiones'} en rojo, {d.ambar} en ámbar)",
              f'Exposición estimada: {soles(d.exposicion)} (IGV y 29.5 % de Impuesto a la Renta; sin multas ni intereses)', '', 'HALLAZGOS', *hallazgos]
    if d.observados:
        lineas = []
        for o in d.observados:
            faltan = [v for k, v in DOCUMENTOS.items() if k not in archivados.get(o.ruc, set())]
            estado = 'expediente completo' if not faltan else f"faltan {len(faltan)} de {len(DOCUMENTOS)} documentos ({'; '.join(faltan[:3])}{'…' if len(faltan) > 3 else ''})"
            lineas.append(f"- {o.proveedor or o.ruc} (RUC {o.ruc}): {'; '.join(o.senales) or 'observado'}. {estado[0].upper()}{estado[1:]}")
        partes += ['', 'EXPEDIENTE DE FEHACIENCIA', *lineas]
    recomendaciones = [RECOMENDACION[r.id] for r in sorted(d.revisiones, key=lambda r: (r.estado != 'rojo', list(RECOMENDACION).index(r.id)))
                       if r.estado != 'verde']
    if recomendaciones:
        partes += ['', 'RECOMENDACIONES', *[f'{i}. {t}' for i, t in enumerate(recomendaciones, 1)]]
    partes += ['', nombre, empresa]
    return '\n'.join(partes)


@router.post('/informe')
def ver_informe(d: Informe, token: str = Depends(token_actual)):
    """Informe preliminar con el resultado del análisis (D-262) que envía la pantalla y el expediente de fehaciencia guardado."""
    with transaccion(token) as conn:
        _abrir(conn)
        f = repo.firma(conn)
        return {'texto': informe(d, repo.expediente(conn, d.contribuyente), f['nombre'], f['empresa'])}
