"""NEXIA Comercial y exportación, bloque C.3 (D-148): embarque del pedido con su packing list y su DAM.

Un pedido sale en uno o varios embarques (CE-3). El packing list se arma por rangos de cajas iguales (estilo, color, talla, prendas por caja,
pesos y medidas); no se embarca más de lo pedido, salvo la tolerancia acordada con el cliente (D-156), ni se repite una caja del pedido. Con la DAM numerada el embarque queda embarcado y el
pedido pasa a embarcado parcial o embarcado. El valor FOB por línea sale del precio del pedido, menos flete y seguro si el Incoterm los incluye."""
import io
from datetime import date
from decimal import Decimal
from urllib.parse import quote

from fastapi import APIRouter, Depends, Path, Query
from fastapi.responses import Response
from pydantic import BaseModel, ConfigDict, Field, model_validator
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from app.comercial import calculo
from app.comercial import repositorio as repo
from app.comercial.router import UUID_RE, Anulacion, _abrir, _pedido
from app.comun.errores import ErrorNegocio
from app.comun.sesion import token_actual
from app.db import transaccion

router = APIRouter(prefix='/api/comercial', tags=['comercial'])
PUEDE_EMBARCAR = ('aceptado', 'en_produccion', 'embarcado_parcial')


class Estricto(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)


class Caja(Estricto):
    desde: int = Field(ge=1, le=99999)
    hasta: int = Field(ge=1, le=99999)
    estilo: str = Field(min_length=1, max_length=40)
    color: str = Field(min_length=1, max_length=40)
    talla: str = Field(min_length=1, max_length=10)
    prendas_caja: int = Field(ge=1, le=10000)
    peso_neto: Decimal = Field(gt=0, max_digits=9, decimal_places=3)
    peso_bruto: Decimal = Field(gt=0, max_digits=9, decimal_places=3)
    largo: Decimal = Field(gt=0, max_digits=6, decimal_places=1)
    ancho: Decimal = Field(gt=0, max_digits=6, decimal_places=1)
    alto: Decimal = Field(gt=0, max_digits=6, decimal_places=1)

    @model_validator(mode='after')
    def coherente(self):
        self.estilo, self.color, self.talla = self.estilo.upper(), self.color.upper(), self.talla.upper()
        if self.hasta < self.desde:
            raise ValueError('el rango de cajas va de menor a mayor')
        if self.peso_bruto < self.peso_neto:
            raise ValueError('el peso bruto no puede ser menor que el neto')
        return self


class Embarque(Estricto):
    fecha: date
    puerto: str = Field(min_length=2, max_length=60)
    destino: str = Field(min_length=2, max_length=60)
    nave: str | None = Field(default=None, min_length=2, max_length=60)
    contenedor: str | None = Field(default=None, pattern=r'^[A-Za-z]{4}[0-9]{7}$')
    flete: Decimal = Field(default=Decimal('0'), ge=0, max_digits=14, decimal_places=2)
    seguro: Decimal = Field(default=Decimal('0'), ge=0, max_digits=14, decimal_places=2)
    cajas: list[Caja] = Field(min_length=1, max_length=2000)

    @model_validator(mode='after')
    def sin_cruces(self):
        self.contenedor = self.contenedor.upper() if self.contenedor else None
        rangos = sorted((c.desde, c.hasta) for c in self.cajas)
        for (_, h), (d, _) in zip(rangos, rangos[1:]):
            if d <= h:
                raise ValueError(f'la caja {d} está en dos rangos')
        return self


class Dam(Estricto):
    dam: str = Field(pattern=r'^[0-9]{3}-[0-9]{4}-40-[0-9]{6}$')
    numeracion: date
    embarque: date

    @model_validator(mode='after')
    def fechas(self):
        if self.embarque < self.numeracion:
            raise ValueError('el embarque no puede ser anterior a la numeración de la DAM')
        return self


def _embarque(conn, i: str) -> dict:
    e = repo.embarque(conn, i)
    if e is None:
        raise ErrorNegocio(404, 'NO_EXISTE', 'embarque inexistente')
    p = repo.pedido(conn, e['pedido_id'])
    precios = {(x['estilo'], x['color'], x['talla']): x['precio'] for x in p['lineas']}
    return {**e, **calculo.resumen(e['cajas'], precios, e['flete'], e['seguro'])}


def _estado_pedido(conn, pedido: dict) -> None:
    """Con cada DAM: embarcado si salió todo lo pedido; si no, embarcado parcial."""
    salido = {}
    for e in repo.embarques_del_pedido(conn, pedido['id']):
        if e['estado'] == 'embarcado':
            for c in repo.embarque(conn, e['id'])['cajas']:
                salido[(c['estilo'], c['color'], c['talla'])] = salido.get((c['estilo'], c['color'], c['talla']), 0) + c['prendas']
    completo = all(salido.get((x['estilo'], x['color'], x['talla']), 0) >= x['cantidad'] for x in pedido['lineas'])
    repo.fijar_estado_pedido(conn, pedido['id'], 'embarcado' if completo else 'embarcado_parcial')


@router.post('/pedidos/{pedido_id}/embarques', status_code=201)
def crear(d: Embarque, pedido_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        _abrir(conn, d.fecha.isoformat())
        p = _pedido(conn, pedido_id)
        if p['estado'] not in PUEDE_EMBARCAR:
            raise ErrorNegocio(409, 'ESTADO', f"el pedido {p['registro']} está {p['estado']}: se embarca el pedido aceptado, en producción o embarcado en parte")
        if d.fecha < date.fromisoformat(p['aceptado']):
            raise ErrorNegocio(422, 'DATOS', 'el embarque no puede ser anterior a la aceptación del pedido')
        error = calculo.costos_del_incoterm(p['incoterm'], d.flete, d.seguro)
        if error:
            raise ErrorNegocio(422, 'DATOS', error)
        pedido = {(x['estilo'], x['color'], x['talla']): x['cantidad'] for x in p['lineas']}
        ya = repo.embarcado_por_linea(conn, pedido_id)
        ahora: dict[tuple, int] = {}
        for c in d.cajas:
            clave = (c.estilo, c.color, c.talla)
            if clave not in pedido:
                raise ErrorNegocio(422, 'DATOS', f'{c.estilo} {c.color} {c.talla} no está en el pedido')
            ahora[clave] = ahora.get(clave, 0) + (c.hasta - c.desde + 1) * c.prendas_caja
        tolerancia = repo.tolerancia_del_pedido(conn, pedido_id)          # D-156: lo que el cliente acepta de más (hasta 5 %)
        for clave, n in ahora.items():
            tope = int(pedido[clave] * (100 + tolerancia) / 100)
            if ya.get(clave, 0) + n > tope:
                extra = f' (con el {tolerancia} % de tolerancia del cliente)' if tolerancia else ''
                raise ErrorNegocio(422, 'DATOS', f"de {' '.join(clave)} quedan {tope - ya.get(clave, 0)} prendas por embarcar{extra} y el packing list trae {n}")
        for desde, hasta in repo.cajas_usadas(conn, pedido_id):
            for c in d.cajas:
                if c.desde <= hasta and desde <= c.hasta:
                    raise ErrorNegocio(409, 'DUPLICADO', f'las cajas {max(desde, c.desde)} a {min(hasta, c.hasta)} ya están en otro embarque del pedido')
        datos = d.model_dump(exclude={'cajas'})
        datos['fecha'] = d.fecha.isoformat()
        return _embarque(conn, repo.crear_embarque(conn, p, datos, [c.model_dump() for c in d.cajas]))


@router.get('/pedidos/{pedido_id}/cajas-listas')
def cajas_listas(pedido_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    """D-170: cajas que Manufactura dejó empacadas para el pedido y que faltan embarcar. Por estilo, color y talla se descuentan, caja por caja y en
    orden, las prendas que ya están en embarques del pedido; lo que queda se propone para el próximo packing list con su numeración seguida."""
    with transaccion(token) as conn:
        _abrir(conn, date.today().isoformat(), permiso=False)
        p = _pedido(conn, pedido_id)
        ya = dict(repo.embarcado_por_linea(conn, pedido_id))
        siguiente = 1 + max((h for _, h in repo.cajas_usadas(conn, pedido_id)), default=0)
        pendientes = []
        for c in repo.cajas_por_embarcar(conn, pedido_id):
            clave = (c['estilo'], c['color'], c['talla'])
            cajas = c['hasta'] - c['desde'] + 1
            cubiertas = min(cajas, ya.get(clave, 0) // c['prendas_caja'])
            ya[clave] = ya.get(clave, 0) - cubiertas * c['prendas_caja']
            if cajas - cubiertas > 0:
                n = cajas - cubiertas
                pendientes.append({'estilo': c['estilo'], 'orden': c['orden'], 'desde': siguiente, 'hasta': siguiente + n - 1, 'color': c['color'], 'talla': c['talla'],
                                   'prendas_caja': c['prendas_caja'], 'prendas': n * c['prendas_caja'], 'peso_neto': c['peso_neto'], 'peso_bruto': c['peso_bruto'],
                                   'largo': c['largo'], 'ancho': c['ancho'], 'alto': c['alto']})
                siguiente += n
        return {'pedido': p['registro'], 'cajas': pendientes, 'total': {'cajas': sum(x['hasta'] - x['desde'] + 1 for x in pendientes),
                                                                      'prendas': sum(x['prendas'] for x in pendientes)}}


@router.get('/embarques/{embarque_id}')
def ver(embarque_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        _abrir(conn, date.today().isoformat(), permiso=False)
        return _embarque(conn, embarque_id)


@router.get('/embarques/{embarque_id}/factura-exportacion')
def factura_exportacion(embarque_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    """D-195: propuesta de la factura de exportación del embarque para registrarla en Ventas: cliente, moneda y una línea por estilo, color
    y talla con las prendas embarcadas y su valor al precio del pedido (el valor de venta según el Incoterm; el FOB queda para la DAM).
    Ventas la registra con el embarque_id y la emite; Comercial no escribe en Ventas (D-013)."""
    with transaccion(token) as conn:
        _abrir(conn, date.today().isoformat(), permiso=False)
        e = _embarque(conn, embarque_id)
        if e['estado'] == 'anulado':
            raise ErrorNegocio(409, 'ESTADO', 'el embarque está anulado: no se factura')
        p = repo.pedido(conn, e['pedido_id'])
        desc = {(x['estilo'], x['color'], x['talla']): x['descripcion'] for x in p['lineas']}
        lineas = [{'estilo': x['estilo'], 'color': x['color'], 'talla': x['talla'],
                   'descripcion': f"{x['estilo']} {desc[(x['estilo'], x['color'], x['talla'])]} · {x['color']} · talla {x['talla']}"[:250],
                   'cantidad': x['prendas'], 'precio': x['precio'], 'valor': x['valor']} for x in e['lineas']]
        return {'embarque_id': embarque_id, 'embarque': e['registro'], 'cliente_id': repo.cliente_del_embarque(conn, embarque_id), 'cliente': e['cliente'],
                'po_numero': e['po_numero'], 'incoterm': e['incoterm'], 'moneda': e['moneda'], 'fecha': e['dam_embarque'] or e['fecha'],
                'lineas': lineas, 'total': e['totales']['valor'], 'fob': e['totales']['fob']}


@router.put('/embarques/{embarque_id}/dam')
def dam(d: Dam, embarque_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    """Con la DAM numerada el embarque queda embarcado y el pedido pasa a embarcado parcial o embarcado."""
    with transaccion(token) as conn:
        _abrir(conn, d.numeracion.isoformat())
        e = _embarque(conn, embarque_id)
        if e['estado'] != 'preparado':
            raise ErrorNegocio(409, 'ESTADO', f"el embarque {e['registro']} está {e['estado']}")
        otro = repo.dam_registrada(conn, d.dam, embarque_id)
        if otro:
            raise ErrorNegocio(409, 'DUPLICADO', f'la DAM {d.dam} ya está en el embarque {otro}')
        repo.registrar_dam(conn, embarque_id, {'dam': d.dam, 'numeracion': d.numeracion.isoformat(), 'embarque': d.embarque.isoformat()})
        _estado_pedido(conn, repo.pedido(conn, e['pedido_id']))
        return _embarque(conn, embarque_id)


@router.post('/embarques/{embarque_id}/anulacion')
def anular(d: Anulacion, embarque_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    """Solo antes de la DAM: las cajas y prendas vuelven a quedar libres para otro embarque."""
    with transaccion(token) as conn:
        _abrir(conn, date.today().isoformat())
        e = _embarque(conn, embarque_id)
        if e['estado'] != 'preparado':
            raise ErrorNegocio(409, 'ESTADO', f"el embarque {e['registro']} está {e['estado']}: con DAM ya no se anula")
        repo.anular_embarque(conn, embarque_id, d.motivo)
        return _embarque(conn, embarque_id)


def _pdf(e: dict, empresa: dict) -> bytes:
    salida = io.BytesIO()
    hoja = SimpleDocTemplate(salida, pagesize=landscape(A4), leftMargin=28, rightMargin=28, topMargin=28, bottomMargin=28,
                             title=f"Packing list {e['registro']}", author=empresa['razon_social'])
    est = getSampleStyleSheet()
    n = lambda v, d=0: f'{v:,.{d}f}'
    cabecera = [[f"Exportador: {empresa['razon_social']} · RUC {empresa['ruc']}", f"Embarque {e['registro']} · {e['fecha']}"],
                [f"Cliente: {e['cliente']} · PO {e['po_numero']} · pedido {e['pedido']}", f"Incoterm {e['incoterm']} · {e['puerto']} - {e['destino']}"],
                [f"Nave: {e['nave'] or '-'} · Contenedor: {e['contenedor'] or '-'}", f"DAM: {e['dam'] or 'por numerar'}"]]
    filas = [['Cajas', 'N.°', 'Estilo', 'Color', 'Talla', 'Prendas/caja', 'Prendas', 'Neto kg/caja', 'Bruto kg/caja', 'Medidas cm']]
    for c in e['cajas']:
        filas.append([f"{c['desde']}-{c['hasta']}", c['cajas'], c['estilo'], c['color'], c['talla'], c['prendas_caja'], n(c['prendas']),
                      n(c['peso_neto'], 3), n(c['peso_bruto'], 3), f"{c['largo']} x {c['ancho']} x {c['alto']}"])
    t = e['totales']
    filas.append(['Total', n(t['cajas']), '', '', '', '', n(t['prendas']), f"{n(t['peso_neto'], 3)} kg", f"{n(t['peso_bruto'], 3)} kg", f"{n(t['volumen'], 3)} m3"])
    tabla = Table(filas, repeatRows=1)
    tabla.setStyle(TableStyle([('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1F3864')), ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
                               ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'), ('FONTNAME', (0, -1), (-1, -1), 'Helvetica-Bold'), ('FONTSIZE', (0, 0), (-1, -1), 8),
                               ('GRID', (0, 0), (-1, -1), 0.3, colors.grey), ('ALIGN', (5, 1), (8, -1), 'RIGHT'), ('ALIGN', (1, 1), (1, -1), 'RIGHT')]))
    valores = [['Estilo', 'Color', 'Talla', 'Prendas', f"Precio {e['moneda']}", 'Valor', 'Valor FOB']]
    for x in e['lineas']:
        valores.append([x['estilo'], x['color'], x['talla'], n(x['prendas']), n(x['precio'], 4), n(x['valor'], 2), n(x['fob'], 2)])
    valores.append(['Total', '', '', n(t['prendas']), '', n(t['valor'], 2), n(t['fob'], 2)])
    tv = Table(valores, repeatRows=1)
    tv.setStyle(TableStyle([('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#BF8F00')), ('TEXTCOLOR', (0, 0), (-1, 0), colors.white), ('FONTSIZE', (0, 0), (-1, -1), 8),
                            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'), ('FONTNAME', (0, -1), (-1, -1), 'Helvetica-Bold'), ('GRID', (0, 0), (-1, -1), 0.3, colors.grey),
                            ('ALIGN', (3, 1), (-1, -1), 'RIGHT')]))
    partes = [Paragraph('PACKING LIST', est['Title']), Table(cabecera, colWidths=[420, 330]), Spacer(1, 10), tabla, Spacer(1, 12), tv]
    if t['flete'] or t['seguro']:
        partes.append(Paragraph(f"Valor FOB = valor {e['incoterm']} {n(t['valor'], 2)} - flete {n(t['flete'], 2)} - seguro {n(t['seguro'], 2)}, prorrateados por línea.",
                                est['Normal']))
    hoja.build(partes)
    return salida.getvalue()


@router.get('/embarques/{embarque_id}/packing-list')
def packing_list(embarque_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        _abrir(conn, date.today().isoformat(), permiso=False)
        e = _embarque(conn, embarque_id)
        contenido = _pdf(e, repo.empresa_actual(conn))
    return Response(content=contenido, media_type='application/pdf',
                    headers={'Content-Disposition': f"attachment; filename*=UTF-8''{quote('Packing list ' + e['registro'] + '.pdf')}",
                             'X-Content-Type-Options': 'nosniff'})


# ---- Tablero comercial (D-160) ----
@router.get('/tablero')
def tablero(desde: date = Query(), hasta: date = Query(), al: date | None = Query(default=None), token: str = Depends(token_actual)):
    """Pedidos vigentes con su avance de embarque y atraso contra la fecha pactada (al corte), y embarques del rango con su valor FOB y DAM."""
    if hasta < desde or (hasta - desde).days > 366:
        raise ErrorNegocio(422, 'DATOS', 'el rango va de desde a hasta y no pasa de un año')
    corte = al or date.today()
    with transaccion(token) as conn:
        _abrir(conn, corte.isoformat(), permiso=False)
        pedidos = []
        for p in repo.tablero_pedidos(conn):
            atraso = max((corte - date.fromisoformat(p['embarque'])).days, 0)
            pedidos.append({k: p[k] for k in ('id', 'registro', 'cliente', 'po_numero', 'moneda', 'embarque', 'estado', 'prendas', 'valor', 'embarcadas')}
                           | {'avance_pct': (Decimal(p['embarcadas'] * 100) / p['prendas']).quantize(Decimal('0.01')) if p['prendas'] else None,
                              'dias_atraso': atraso})
        embarques = []
        for i in repo.embarques_en(conn, desde.isoformat(), hasta.isoformat()):
            e = _embarque(conn, i)
            embarques.append({'id': e['id'], 'registro': e['registro'], 'pedido': e['pedido'], 'cliente': e['cliente'], 'fecha': e['dam_embarque'] or e['fecha'],
                              'dam': e['dam'], 'estado': e['estado'], 'moneda': e['moneda'], 'prendas': e['totales']['prendas'], 'fob': e['totales']['fob']})
        fob: dict[str, Decimal] = {}
        for e in embarques:
            if e['estado'] == 'embarcado':
                fob[e['moneda']] = fob.get(e['moneda'], Decimal('0.00')) + Decimal(str(e['fob']))
        return {'resumen': {'pedidos_vigentes': len(pedidos), 'atrasados': sum(1 for p in pedidos if p['dias_atraso'] > 0),
                            'prendas_por_embarcar': sum(max(p['prendas'] - p['embarcadas'], 0) for p in pedidos),
                            'embarques': len(embarques), 'fob_embarcado': {k: fob[k] for k in sorted(fob)},
                            'dam': repo.rectificaciones_abiertas(conn, corte.isoformat())},      # D-201: notas de exportación por rectificar
                'pedidos': pedidos, 'embarques': embarques}
