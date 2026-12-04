"""NEXIA Manufactura: paquetes por color y talla y su envío al taller (D-182).

La OP se habilita en paquetes de un tamaño dado (en el ERP de referencia, unas 30 prendas) por color y talla, con la numeración inicial y
final de sus prendas, la fecha de habilitado y la partida de tela. El paquete va al taller con la orden de servicio de la etapa (D-181) y
vuelve completo: sus prendas buenas, de segunda y la merma. El envío y la devolución generan el parte de avance de la etapa, que sigue
siendo el total de la OP (D-161). El vale de envío se imprime para el taller con la guía."""
import io
from datetime import date
from decimal import Decimal

from fastapi import APIRouter, Depends, Path
from fastapi.responses import Response
from pydantic import Field, model_validator
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfgen.canvas import Canvas

from app.comun.errores import ErrorNegocio
from app.comun.sesion import token_actual
from app.db import transaccion
from app.manufactura import repositorio_talleres as repo
from app.manufactura.router import UUID_RE, Avance, Estricto, _abrir, _op, registrar_avance
from app.manufactura.talleres import _detalle

router = APIRouter(prefix='/api/manufactura', tags=['manufactura'])
GUIA = r'^[A-Za-z0-9]{1,4}-[0-9]{1,8}$'
TALLAS = ['XXXS', 'XXS', 'XS', 'S', 'M', 'L', 'XL', 'XXL', 'XXXL', '1X', '2X', '3X', '4X']


class Habilitado(Estricto):
    fecha: date
    tamano: int = Field(ge=1, le=500)
    partida: str | None = Field(default=None, pattern=r'^[A-Za-z0-9-]{1,20}$')
    orden_tallas: list[str] = Field(default_factory=list, max_length=40)

    @model_validator(mode='after')
    def mayusculas(self):
        self.partida = self.partida.upper() if self.partida else None
        self.orden_tallas = [t.strip().upper() for t in self.orden_tallas]
        return self


class Envio(Estricto):
    fecha: date
    guia: str = Field(pattern=GUIA)
    paquetes: list[int] = Field(min_length=1, max_length=500)

    @model_validator(mode='after')
    def sin_repetir(self):
        self.guia = self.guia.upper()
        if len(set(self.paquetes)) < len(self.paquetes):
            raise ValueError('cada paquete va una sola vez')
        return self


class PaqueteDevuelto(Estricto):
    numero: int = Field(ge=1, le=9999)
    buenas: int = Field(ge=0, le=100_000)
    segunda: int = Field(default=0, ge=0, le=100_000)
    merma: int = Field(default=0, ge=0, le=100_000)


class Devolucion(Estricto):
    fecha: date
    guia: str | None = Field(default=None, pattern=GUIA)
    paquetes: list[PaqueteDevuelto] = Field(min_length=1, max_length=500)

    @model_validator(mode='after')
    def sin_repetir(self):
        self.guia = self.guia.upper() if self.guia else None
        if len({p.numero for p in self.paquetes}) < len(self.paquetes):
            raise ValueError('cada paquete va una sola vez')
        return self


def clave_talla(talla: str, preferido: list[str]) -> tuple:
    """Orden de las tallas: el que pide el usuario, luego el usual de prendas (XS, S, M, L, XL…), luego las numéricas y al final las demás."""
    t = talla.upper()
    if t in preferido:
        return (0, preferido.index(t), '')
    if t in TALLAS:
        return (1, TALLAS.index(t), '')
    try:
        return (2, float(t), '')
    except ValueError:
        return (3, 0, t)


def armar(tallas: list[dict], tamano: int, preferido: list[str]) -> list[dict]:
    """Paquetes de hasta `tamano` prendas por color y talla, con la numeración de prendas corrida en toda la OP."""
    lista, numero, prenda = [], 0, 1
    for t in sorted(tallas, key=lambda x: (x['color'], clave_talla(x['talla'], preferido))):
        queda = t['cantidad']
        while queda > 0:
            n = min(tamano, queda)
            numero += 1
            lista.append({'numero': numero, 'color': t['color'], 'talla': t['talla'], 'desde': prenda, 'hasta': prenda + n - 1, 'cantidad': n})
            prenda += n
            queda -= n
    return lista


@router.post('/ops/{op_id}/paquetes', status_code=201)
def habilitar(d: Habilitado, op_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    """Habilita la OP en paquetes por color y talla. Se puede volver a habilitar mientras ningún paquete haya ido a un taller."""
    with transaccion(token) as conn:
        _abrir(conn, d.fecha.isoformat())
        x = _op(conn, op_id)
        if x['estado'] not in ('abierta', 'en_proceso'):
            raise ErrorNegocio(409, 'ESTADO', f"la OP {x['registro']} está {x['estado'].replace('_', ' ')}")
        if d.fecha < date.fromisoformat(x['fecha']):
            raise ErrorNegocio(422, 'DATOS', 'el habilitado no puede ser anterior a la OP')
        tallas = repo.tallas(conn, op_id)
        if not tallas:
            raise ErrorNegocio(422, 'DATOS', f"la OP {x['registro']} no tiene su distribución por color y talla")
        if repo.paquetes_en_taller(conn, op_id):
            raise ErrorNegocio(409, 'ESTADO', f"la OP {x['registro']} ya tiene paquetes enviados a un taller: no se vuelve a habilitar")
        lista = armar(tallas, d.tamano, d.orden_tallas)
        if len(lista) > 9999:
            raise ErrorNegocio(422, 'DATOS', f'salen {len(lista)} paquetes: el tope es 9999, aumente el tamaño del paquete')
        repo.habilitar(conn, op_id, d.fecha.isoformat(), d.partida, lista)
        return repo.paquetes(conn, op_id)


@router.get('/ops/{op_id}/paquetes')
def ver_paquetes(op_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        _abrir(conn, date.today().isoformat(), permiso=False)
        _op(conn, op_id)
        return repo.paquetes(conn, op_id)


def _orden_emitida(conn, orden_id: str) -> dict:
    o = _detalle(conn, orden_id)
    if o['estado'] != 'emitida':
        raise ErrorNegocio(409, 'ESTADO', f"la orden de servicio {o['registro']} está {o['estado']}")
    return o


@router.post('/ordenes-servicio/{orden_id}/envios', status_code=201)
def enviar(d: Envio, orden_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    """Paquetes que salen al taller con su guía: entran a la etapa de la orden por el total de sus prendas."""
    with transaccion(token) as conn:
        _abrir(conn, d.fecha.isoformat())
        o = _orden_emitida(conn, orden_id)
        if d.fecha < date.fromisoformat(o['fecha']):
            raise ErrorNegocio(422, 'DATOS', 'el envío no puede ser anterior a la orden de servicio')
        todos = {p['numero']: p for p in repo.paquetes(conn, o['op_id'])}
        if faltan := [str(n) for n in d.paquetes if n not in todos]:
            raise ErrorNegocio(422, 'DATOS', f"paquete inexistente en la OP {o['op']}: {', '.join(faltan)}")
        if ya := [str(n) for n in d.paquetes if any(t['etapa'] == o['etapa'] for t in todos[n]['talleres'])]:
            raise ErrorNegocio(409, 'DUPLICADO', f"ya fueron a {o['etapa_nombre']}: paquete {', '.join(ya)}")
        total = sum(todos[n]['cantidad'] for n in d.paquetes)
        envio = registrar_avance(conn, o['op_id'], Avance(fecha=d.fecha, etapa=o['etapa'], entra=Decimal(total), guia=d.guia,
                                                         observacion=f"Paquetes al taller, orden {o['registro']}"))
        repo.enviar(conn, orden_id, o['op_id'], sorted(d.paquetes), envio)
        return _detalle(conn, orden_id)


@router.post('/ordenes-servicio/{orden_id}/devoluciones', status_code=201)
def devolver(d: Devolucion, orden_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    """Paquetes que vuelven del taller completos: sus prendas buenas, de segunda y la merma suman las del paquete."""
    with transaccion(token) as conn:
        _abrir(conn, d.fecha.isoformat())
        o = _orden_emitida(conn, orden_id)
        en = {p['numero']: p for p in repo.paquetes_de_orden(conn, orden_id)}
        if faltan := [str(p.numero) for p in d.paquetes if p.numero not in en]:
            raise ErrorNegocio(422, 'DATOS', f"no se envió al taller de la orden {o['registro']}: paquete {', '.join(faltan)}")
        if ya := [str(p.numero) for p in d.paquetes if en[p.numero]['estado'] == 'devuelto']:
            raise ErrorNegocio(409, 'DUPLICADO', f"ya volvió del taller: paquete {', '.join(ya)}")
        for p in d.paquetes:
            if p.buenas + p.segunda + p.merma != en[p.numero]['cantidad']:
                raise ErrorNegocio(422, 'DATOS', f"el paquete {p.numero} tiene {en[p.numero]['cantidad']} prendas y vuelven {p.buenas + p.segunda + p.merma}")
            if date.fromisoformat(en[p.numero]['enviado']) > d.fecha:
                raise ErrorNegocio(422, 'DATOS', f"el paquete {p.numero} se envió el {en[p.numero]['enviado']}: no vuelve antes")
        suma = {k: sum(getattr(p, k) for p in d.paquetes) for k in ('buenas', 'segunda', 'merma')}
        vuelta = registrar_avance(conn, o['op_id'], Avance(fecha=d.fecha, etapa=o['etapa'], sale=Decimal(suma['buenas']), segunda=Decimal(suma['segunda']),
                                                          merma=Decimal(suma['merma']), guia=d.guia, observacion=f"Paquetes del taller, orden {o['registro']}"))
        repo.devolver(conn, orden_id, [p.model_dump() for p in d.paquetes], vuelta)
        return _detalle(conn, orden_id)


@router.get('/ordenes-servicio/{orden_id}/envios/{envio_id}/pdf')
def vale(orden_id: str = Path(pattern=UUID_RE), envio_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    """Vale de envío de paquetes al taller: va con la guía."""
    with transaccion(token) as conn:
        _abrir(conn, date.today().isoformat(), permiso=False)
        o = _detalle(conn, orden_id)
        lista = [p for p in o['paquetes'] if p['envio_id'] == envio_id]
        if not lista:
            raise ErrorNegocio(404, 'NO_EXISTE', 'envío inexistente en la orden de servicio')
        contenido = imprimir_vale(repo.empresa_actual(conn), o, lista)
        return Response(content=contenido, media_type='application/pdf',
                        headers={'Content-Disposition': f'inline; filename="envio_{o["registro"]}_{lista[0]["guia_envio"]}.pdf"', 'Cache-Control': 'no-store'})


def imprimir_vale(empresa: dict, o: dict, lista: list[dict]) -> bytes:
    buf = io.BytesIO()
    lienzo = Canvas(buf, pagesize=A4)
    lienzo.setTitle(f"Envío de paquetes {o['registro']}")
    ancho, alto = A4
    m = 15 * mm
    x0, x1, y = m, ancho - m, alto - m
    lienzo.setFont('Helvetica-Bold', 13)
    lienzo.drawString(x0, y - 6 * mm, empresa['razon_social'])
    lienzo.drawRightString(x1, y - 6 * mm, 'Envío de paquetes al taller')
    lienzo.setFont('Helvetica', 9)
    lienzo.drawString(x0, y - 11 * mm, f"RUC {empresa['ruc']}")
    lienzo.drawRightString(x1, y - 11 * mm, f"Guía {lista[0]['guia_envio']} · {lista[0]['enviado']}")
    y -= 22 * mm
    for t in (f"Taller: {o['taller']} (RUC {o['ruc']})", f"Orden de servicio {o['registro']} · {o['etapa_nombre']} · OP {o['op']}" + (f" · pedido {o['pedido']}" if o['pedido'] else ''),
              f"Producto: {o['producto']} {o['descripcion']}"):
        lienzo.drawString(x0, y, t[:120]); y -= 5 * mm
    y -= 4 * mm
    cols = ((x0, 'Paquete'), (x0 + 22 * mm, 'Color'), (x0 + 72 * mm, 'Talla'), (x0 + 92 * mm, 'Prendas del'), (x0 + 122 * mm, 'Partida'))
    lienzo.setFont('Helvetica-Bold', 9)
    for cx, t in cols:
        lienzo.drawString(cx, y, t)
    lienzo.drawRightString(x1, y, 'Cantidad')
    lienzo.line(x0, y - 2 * mm, x1, y - 2 * mm)
    lienzo.setFont('Helvetica', 9)
    for p in lista:
        y -= 5 * mm
        if y < m + 30 * mm:
            lienzo.showPage(); lienzo.setFont('Helvetica', 9); y = alto - m
        for (cx, _), t in zip(cols, (f"{p['numero']:03d}", p['color'][:28], p['talla'], f"{p['desde']} al {p['hasta']}", p['partida'] or '')):
            lienzo.drawString(cx, y, t)
        lienzo.drawRightString(x1, y, str(p['cantidad']))
    y -= 7 * mm
    lienzo.setFont('Helvetica-Bold', 9)
    lienzo.drawString(x0, y, f"{len(lista)} paquetes")
    lienzo.drawRightString(x1, y, f"Total {sum(p['cantidad'] for p in lista)} prendas")
    lienzo.setFont('Helvetica', 9)
    lienzo.line(x0, m + 15 * mm, x0 + 70 * mm, m + 15 * mm)
    lienzo.drawCentredString(x0 + 35 * mm, m + 10 * mm, 'Entregado por')
    lienzo.line(x1 - 70 * mm, m + 15 * mm, x1, m + 15 * mm)
    lienzo.drawCentredString(x1 - 35 * mm, m + 10 * mm, 'Recibido por el taller')
    lienzo.save()
    return buf.getvalue()
