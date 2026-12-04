"""NEXIA Agroexportación A.6: pallets y despacho (D-185).

El pallet se arma con cajas de órdenes de proceso cerradas, por presentación, calibre y categoría, sin pasar de lo producido; queda en
una cámara de frío. El despacho (DPA) carga pallets en un contenedor (ISO 6346) con su precinto, termógrafo, certificado fitosanitario de
SENASA y certificado de origen, y emite el packing list por pallet. Desde el pallet se llega a la orden de proceso, a los lotes de
recepción y al productor o lote de campo (AG-3). El despacho es físico: la factura de exportación, la DAM y el costo de ventas son de Ventas
y Comercial."""
import io
from datetime import date
from decimal import Decimal
from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query
from fastapi.responses import Response
from pydantic import Field, model_validator
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfgen.canvas import Canvas

from app.agro import repositorio_despacho as repo
from app.agro import repositorio_proceso as repo_proceso
from app.agro.router import DOCUMENTO, UUID_RE, Estricto, _abrir, _existe
from app.comun.errores import ErrorNegocio
from app.comun.sesion import token_actual
from app.db import transaccion

router = APIRouter(prefix='/api/agro', tags=['agro'])
CLASE = r'^[A-Za-z0-9+-]{1,10}$'


class CajasPallet(Estricto):
    proceso_id: str = Field(pattern=UUID_RE)
    presentacion: str = Field(pattern=r'^[A-Za-z0-9-]{1,12}$')
    calibre: str | None = Field(default=None, pattern=CLASE)
    categoria: str | None = Field(default=None, pattern=CLASE)
    cajas: int = Field(ge=1, le=10_000)


class Pallet(Estricto):
    codigo: str = Field(pattern=r'^[A-Za-z0-9-]{1,20}$')
    fecha: date
    camara: str | None = Field(default=None, min_length=1, max_length=30)
    cajas: list[CajasPallet] = Field(min_length=1, max_length=50)

    @model_validator(mode='after')
    def mayusculas(self):
        self.codigo = self.codigo.upper()
        for c in self.cajas:
            c.presentacion = c.presentacion.upper()
            c.calibre = c.calibre.upper() if c.calibre else None
            c.categoria = c.categoria.upper() if c.categoria else None
        claves = [(c.proceso_id, c.presentacion, c.calibre, c.categoria) for c in self.cajas]
        if len(set(claves)) < len(claves):
            raise ValueError('cada orden, presentación, calibre y categoría va una sola vez en el pallet')
        return self


class Despacho(Estricto):
    fecha: date
    contenedor: str = Field(pattern=r'^[A-Za-z]{4}[0-9]{7}$')
    precinto: str = Field(pattern=r'^[A-Za-z0-9-]{3,20}$')
    termografo: str | None = Field(default=None, pattern=r'^[A-Za-z0-9-]{3,30}$')
    certificado_fitosanitario: str | None = Field(default=None, min_length=3, max_length=30)
    certificado_origen: str | None = Field(default=None, min_length=3, max_length=30)
    cliente_documento: str | None = Field(default=None, pattern=DOCUMENTO)
    puerto_destino: str = Field(min_length=2, max_length=60)
    observacion: str | None = Field(default=None, min_length=2, max_length=200)
    pallets: list[Annotated[str, Field(pattern=UUID_RE)]] = Field(min_length=1, max_length=40)

    @model_validator(mode='after')
    def mayusculas(self):
        self.contenedor = self.contenedor.upper()
        self.precinto = self.precinto.upper()
        self.termografo = self.termografo.upper() if self.termografo else None
        if len(set(self.pallets)) < len(self.pallets):
            raise ValueError('cada pallet va una sola vez')
        return self


@router.post('/pallets', status_code=201)
def armar(d: Pallet, token: str = Depends(token_actual)):
    """Pallet con cajas de órdenes de proceso cerradas; no se paletiza más de lo producido."""
    with transaccion(token) as conn:
        _abrir(conn, d.fecha.isoformat(), 'agro.recepcion.registrar')
        if repo.codigo_usado(conn, d.codigo):
            raise ErrorNegocio(409, 'DUPLICADO', f'el pallet {d.codigo} ya existe')
        for c in d.cajas:
            p = _existe(repo_proceso.proceso(conn, c.proceso_id), 'orden de proceso')
            if p['estado'] != 'cerrada':
                raise ErrorNegocio(409, 'ESTADO', f"la orden de proceso {p['registro']} está {p['estado']}: se paletiza lo de órdenes cerradas")
            if d.fecha < date.fromisoformat(p['cierre']['fecha']):
                raise ErrorNegocio(422, 'DATOS', f"el pallet no puede ser anterior al cierre de {p['registro']}")
            libre = next((x['libres'] for x in repo.cajas_libres(conn, c.proceso_id)
                          if (x['presentacion'], x['calibre'], x['categoria']) == (c.presentacion, c.calibre, c.categoria)), 0)
            if c.cajas > libre:
                que = ' '.join(x for x in (c.presentacion, c.calibre, c.categoria) if x)
                raise ErrorNegocio(422, 'DATOS', f"de {p['registro']} quedan {libre} cajas {que} sin paletizar")
        i = repo.crear_pallet(conn, {'codigo': d.codigo, 'fecha': d.fecha.isoformat(), 'camara': d.camara}, [c.model_dump() for c in d.cajas])
        return repo.pallet(conn, i)


@router.get('/pallets')
def listar_pallets(libres: bool = Query(default=False), token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        _abrir(conn, date.today().isoformat(), None)
        return repo.pallets(conn, libres)


@router.get('/pallets/{pallet_id}')
def ver_pallet(pallet_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    """El pallet con su detalle y su origen: órdenes de proceso, lotes de recepción, productor o fundo y lote de campo."""
    with transaccion(token) as conn:
        _abrir(conn, date.today().isoformat(), None)
        return _existe(repo.pallet(conn, pallet_id), 'pallet')


@router.post('/despachos', status_code=201)
def despachar(d: Despacho, token: str = Depends(token_actual)):
    """Contenedor con sus pallets y documentos de exportación. Un pallet sale una sola vez y no antes de armarse."""
    with transaccion(token) as conn:
        _abrir(conn, d.fecha.isoformat(), 'agro.recepcion.registrar')
        ps = repo.pallets_por_id(conn, d.pallets)
        if faltan := [p for p in d.pallets if p not in ps]:
            raise ErrorNegocio(404, 'NO_EXISTE', f"pallet inexistente: {', '.join(faltan)}")
        if salidos := [f"{ps[p]['codigo']} ({ps[p]['despacho']})" for p in d.pallets if ps[p]['despacho']]:
            raise ErrorNegocio(409, 'DUPLICADO', f"ya se despachó el pallet {', '.join(salidos)}")
        if tarde := [ps[p]['codigo'] for p in d.pallets if date.fromisoformat(ps[p]['fecha']) > d.fecha]:
            raise ErrorNegocio(422, 'DATOS', f"el despacho no puede ser anterior al armado del pallet {', '.join(tarde)}")
        cliente = None
        if d.cliente_documento:
            c = repo.tercero(conn, d.cliente_documento)
            if c is None:
                raise ErrorNegocio(422, 'DATOS', f'el cliente con documento {d.cliente_documento} no está registrado en Terceros')
            cliente = c['id']
        datos = d.model_dump(mode='json', exclude={'pallets', 'cliente_documento'})
        doc = repo.crear_despacho(conn, {**datos, 'cliente_id': cliente}, d.pallets)
        return repo.despacho(conn, doc)


@router.get('/despachos')
def listar_despachos(desde: date = Query(), hasta: date = Query(), token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        _abrir(conn, date.today().isoformat(), None)
        return repo.despachos(conn, desde.isoformat(), hasta.isoformat())


@router.get('/despachos/{despacho_id}')
def ver_despacho(despacho_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        _abrir(conn, date.today().isoformat(), None)
        return _existe(repo.despacho(conn, despacho_id), 'despacho')


@router.get('/despachos/{despacho_id}/packing-list')
def packing_list(despacho_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    """Packing list del contenedor, pallet por pallet."""
    with transaccion(token) as conn:
        _abrir(conn, date.today().isoformat(), None)
        x = _existe(repo.despacho(conn, despacho_id), 'despacho')
        contenido = imprimir(repo.empresa_actual(conn), x)
        return Response(content=contenido, media_type='application/pdf',
                        headers={'Content-Disposition': f'inline; filename="packing_list_{x["registro"]}.pdf"', 'Cache-Control': 'no-store'})


def imprimir(empresa: dict, x: dict) -> bytes:
    buf = io.BytesIO()
    lienzo = Canvas(buf, pagesize=A4)
    lienzo.setTitle(f"Packing list {x['registro']}")
    ancho, alto = A4
    m = 15 * mm
    x0, x1, y = m, ancho - m, alto - m
    lienzo.setFont('Helvetica-Bold', 13)
    lienzo.drawString(x0, y - 6 * mm, empresa['razon_social'])
    lienzo.drawRightString(x1, y - 6 * mm, f"Packing list {x['registro']}")
    lienzo.setFont('Helvetica', 9)
    lienzo.drawString(x0, y - 11 * mm, f"RUC {empresa['ruc']}")
    lienzo.drawRightString(x1, y - 11 * mm, f"Fecha {x['fecha']}")
    y -= 22 * mm
    for t in (f"Contenedor {x['contenedor']} · precinto {x['precinto']}" + (f" · termógrafo {x['termografo']}" if x['termografo'] else ''),
              f"Destino: {x['puerto_destino']}" + (f" · cliente {x['cliente']}" if x['cliente'] else ''),
              'Certificados: ' + ' · '.join(f'{n} {v}' for n, v in (('fitosanitario', x['certificado_fitosanitario']), ('de origen', x['certificado_origen'])) if v) if
              (x['certificado_fitosanitario'] or x['certificado_origen']) else 'Certificados: por emitir'):
        lienzo.drawString(x0, y, t[:120]); y -= 5 * mm
    y -= 4 * mm
    cols = ((x0, 'Pallet'), (x0 + 30 * mm, 'Presentación'), (x0 + 80 * mm, 'Calibre'), (x0 + 100 * mm, 'Categoría'), (x0 + 125 * mm, 'Proceso'))
    lienzo.setFont('Helvetica-Bold', 9)
    for cx, t in cols:
        lienzo.drawString(cx, y, t)
    lienzo.drawRightString(x1 - 25 * mm, y, 'Cajas'); lienzo.drawRightString(x1, y, 'Kilos')
    lienzo.line(x0, y - 2 * mm, x1, y - 2 * mm)
    lienzo.setFont('Helvetica', 9)
    for p in x['packing']:
        y -= 5 * mm
        if y < m + 20 * mm:
            lienzo.showPage(); lienzo.setFont('Helvetica', 9); y = alto - m
        for (cx, _), t in zip(cols, (p['pallet'], p['presentacion_nombre'][:28], p['calibre'] or '', p['categoria'] or '', p['proceso'])):
            lienzo.drawString(cx, y, t)
        lienzo.drawRightString(x1 - 25 * mm, y, str(p['cajas'])); lienzo.drawRightString(x1, y, f"{p['kilos']:,.3f}")
    y -= 7 * mm
    lienzo.setFont('Helvetica-Bold', 9)
    cajas = sum(p['cajas'] for p in x['packing'])
    kilos = sum((p['kilos'] for p in x['packing']), Decimal('0'))
    lienzo.drawString(x0, y, f"{x['pallets']} pallets")
    lienzo.drawRightString(x1 - 25 * mm, y, f'{cajas}'); lienzo.drawRightString(x1, y, f'{kilos:,.3f}')
    lienzo.save()
    return buf.getvalue()
