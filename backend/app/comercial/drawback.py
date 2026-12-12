"""NEXIA Comercial y exportación, bloque C.5 (D-208): drawback (restitución simplificada de derechos arancelarios).

La solicitud numerada en SUNAT agrupa embarques embarcados con su DAM. Por embarque: subpartida, FOB en US$, costo de producción (tope del
50 %) y el sustento del insumo importado. Restitución = mínimo entre la tasa vigente a la fecha de numeración por el FOB y el 50 % del costo
de producción. Controles: 180 días hábiles desde el término del embarque, US$ 20 millones de FOB por subpartida en el año y un embarque en
una sola solicitud. Al numerarse se provisiona (cargo 169902, abono 759903) y la cuenta por cobrar a SUNAT pasa a la cartera de Tesorería;
la resolución que aprueba menos o rechaza ajusta la provisión y la cartera con un documento RDB."""
from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from typing import Literal

from fastapi import APIRouter, Depends, Path, Query
from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.comercial import repositorio_drawback as repo
from app.comercial.embarques import _embarque
from app.comercial.router import UUID_RE, _abrir
from app.comun import calendario
from app.comun.errores import ErrorNegocio
from app.comun.sesion import token_actual
from app.db import transaccion
from app.plataforma import eventos

router = APIRouter(prefix='/api/comercial/drawback', tags=['comercial'])
PLAZO_HABILES = 180
TOPE_SUBPARTIDA = Decimal('20000000.00')
SUNAT_RUC, SUNAT_NOMBRE = '20131312955', 'SUPERINTENDENCIA NACIONAL DE ADUANAS Y DE ADMINISTRACION TRIBUTARIA - SUNAT'
C2 = Decimal('0.01')


class Estricto(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)


# ---- tasas ----
class Tasa(Estricto):
    desde: date
    tasa: Decimal = Field(ge=0, le=100, max_digits=5, decimal_places=2)
    norma: str = Field(min_length=3, max_length=120)


@router.get('/tasas')
def tasas(token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        _abrir(conn, date.today().isoformat(), False)
        return repo.tasas(conn)


@router.post('/tasas', status_code=201)
def nueva_tasa(d: Tasa, token: str = Depends(token_actual)):
    """Una tasa nueva rige desde su fecha; no se cambia una vigencia que ya tiene solicitudes numeradas."""
    with transaccion(token) as conn:
        _abrir(conn, date.today().isoformat())
        if repo.tasa_existe(conn, d.desde.isoformat()):
            raise ErrorNegocio(409, 'EXISTE', f'ya hay una tasa desde el {d.desde.isoformat()}')
        usada = repo.solicitud_desde(conn, d.desde.isoformat())
        if usada:
            raise ErrorNegocio(409, 'ESTADO', f'la solicitud {usada} ya se numeró con la tasa anterior en esa vigencia: la nueva tasa va desde una fecha posterior')
        repo.crear_tasa(conn, d.model_dump(mode='json'))
        return repo.tasas(conn)


# ---- embarques por solicitar ----
def _plazo(embarque: str) -> tuple[str, int]:
    limite = calendario.sumar_habiles(date.fromisoformat(embarque), PLAZO_HABILES)
    return limite.isoformat(), calendario.habiles_entre(date.today(), limite)


@router.get('/embarques')
def embarques(estado: Literal['por_solicitar', 'solicitado', 'vencido'] | None = None, token: str = Depends(token_actual)):
    """Embarques embarcados con su FOB, la fecha límite para pedir el drawback (180 días hábiles desde el embarque) y los días que quedan."""
    with transaccion(token) as conn:
        _abrir(conn, date.today().isoformat(), False)
        r = []
        for e in repo.embarcados(conn):
            limite, quedan = _plazo(e['dam_embarque'])
            x = {**e, 'limite': limite, 'dias_habiles': quedan if not e['solicitud'] else None,
                 'estado_drawback': 'solicitado' if e['solicitud'] else ('vencido' if quedan < 0 else 'por_solicitar')}
            if estado is None or x['estado_drawback'] == estado:
                r.append(x)
        return r


# ---- solicitudes ----
class Linea(Estricto):
    embarque_id: str = Field(pattern=UUID_RE)
    subpartida: str = Field(pattern=r'^[0-9]{10}$')
    costo_produccion: Decimal = Field(gt=0, max_digits=14, decimal_places=2)
    insumo: str = Field(min_length=6, max_length=120)


class Solicitud(Estricto):
    solicitud: str = Field(pattern=r'^[0-9A-Z-]{6,30}$')
    fecha: date
    tipo_cambio: Decimal = Field(gt=0, max_digits=8, decimal_places=4)
    lineas: list[Linea] = Field(min_length=1, max_length=200)

    @model_validator(mode='after')
    def _unicos(self):
        if len({x.embarque_id for x in self.lineas}) != len(self.lineas):
            raise ValueError('un embarque va una sola vez en la solicitud')
        return self


class Resolucion(Estricto):
    estado: Literal['aprobada', 'rechazada']
    fecha: date
    resolucion: str = Field(min_length=3, max_length=60)
    aprobado: Decimal | None = Field(default=None, ge=0, max_digits=14, decimal_places=2)

    @model_validator(mode='after')
    def _importe(self):
        if (self.estado == 'aprobada') != (self.aprobado is not None):
            raise ValueError('el importe aprobado va solo, y siempre, con la aprobación')
        return self


def _sunat(conn) -> str:
    t = repo.tercero(conn, SUNAT_RUC)
    if t:
        return t
    if not repo.puede(conn, 'nucleo.maestro.administrar'):
        raise ErrorNegocio(409, 'CONFIGURACION', f'registre a SUNAT (RUC {SUNAT_RUC}) como tercero: es el deudor del drawback en la cartera')
    return repo.crear_sunat(conn, SUNAT_RUC, SUNAT_NOMBRE)


@router.post('/solicitudes', status_code=201)
def solicitar(d: Solicitud, token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        _abrir(conn, d.fecha.isoformat())
        if repo.solicitud_numero(conn, d.solicitud):
            raise ErrorNegocio(409, 'EXISTE', f'la solicitud {d.solicitud} ya está registrada')
        tasa = repo.tasa_vigente(conn, d.fecha.isoformat())
        if tasa is None:
            raise ErrorNegocio(409, 'CONFIGURACION', f'no hay tasa de restitución vigente al {d.fecha.isoformat()}: regístrela en las tasas del drawback')
        lineas, por_sub = [], {}
        for x in d.lineas:
            e = repo.embarque_ok(conn, x.embarque_id)
            if e is None:
                raise ErrorNegocio(422, 'DATOS', 'embarque inexistente')
            if e['estado'] != 'embarcado':
                raise ErrorNegocio(409, 'ESTADO', f"el embarque {e['registro']} no está embarcado con su DAM")
            if e['solicitud']:
                raise ErrorNegocio(409, 'DUPLICADO', f"el embarque {e['registro']} ya está en la solicitud {e['solicitud']}")
            if e['moneda'] != 'USD':
                raise ErrorNegocio(422, 'DATOS', f"el embarque {e['registro']} está en {e['moneda']}: el drawback se calcula sobre el FOB en dólares")
            limite, _ = _plazo(e['dam_embarque'])
            if d.fecha.isoformat() > limite:
                raise ErrorNegocio(409, 'PLAZO', f"el plazo del embarque {e['registro']} venció el {limite} (180 días hábiles desde el embarque del {e['dam_embarque']})")
            if d.fecha.isoformat() < e['dam_embarque']:
                raise ErrorNegocio(422, 'DATOS', f"la solicitud es anterior al embarque {e['registro']} ({e['dam_embarque']})")
            fob = Decimal(_embarque(conn, x.embarque_id)['totales']['fob']).quantize(C2)
            restitucion = min((fob * tasa['tasa'] / 100).quantize(C2, ROUND_HALF_UP), (x.costo_produccion / 2).quantize(C2, ROUND_HALF_UP))
            por_sub[x.subpartida] = por_sub.get(x.subpartida, Decimal('0')) + fob
            lineas.append({'embarque_id': x.embarque_id, 'subpartida': x.subpartida, 'fob': fob, 'costo_produccion': x.costo_produccion,
                           'insumo': x.insumo, 'restitucion': restitucion})
        for sub, fob in por_sub.items():
            previo = repo.fob_subpartida(conn, sub, d.fecha.year)
            if previo + fob > TOPE_SUBPARTIDA:
                raise ErrorNegocio(409, 'TOPE', f'la subpartida {sub} llegaría a US$ {previo + fob:,.2f} de FOB en {d.fecha.year}: el tope anual es US$ 20,000,000.00')
        sunat = _sunat(conn)
        doc = repo.crear_solicitud(conn, {'solicitud': d.solicitud, 'fecha': d.fecha.isoformat(), 'tasa': tasa['tasa'], 'tipo_cambio': d.tipo_cambio}, lineas, sunat)
        usd = sum((x['restitucion'] for x in lineas), Decimal('0.00'))
        soles = (usd * d.tipo_cambio).quantize(C2, ROUND_HALF_UP)
        if soles > 0:
            _, r = eventos.publicar(conn, 'comercial.drawback', doc, {
                'restitucion': format(soles, 'f'), 'glosa': f'Drawback solicitud {d.solicitud} · US$ {usd} al {d.tipo_cambio}',
                'cartera': {'clase': 'drawback', 'lado': 'cobrar', 'tercero_id': sunat, 'comprobante': f'DRAWBACK {d.solicitud}'[:40], 'fecha': d.fecha.isoformat(),
                            'moneda': 'PEN', 'total': format(soles, 'f'), 'signo': 1}}, d.fecha.isoformat(), solo=('contabilidad', 'tesoreria'))
            if 'contabilidad' in r and r['contabilidad']['asiento_id'] is None:
                raise ErrorNegocio(409, 'SIN_ASIENTO', 'la provisión del drawback no genera asiento con la plantilla vigente')
        return repo.solicitud(conn, doc)


@router.get('/solicitudes')
def solicitudes(estado: Literal['numerada', 'aprobada', 'rechazada'] | None = None, anio: int | None = Query(default=None, ge=2000, le=2100),
                token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        _abrir(conn, date.today().isoformat(), False)
        return repo.solicitudes(conn, estado, anio)


@router.get('/solicitudes/{solicitud_id}')
def ver_solicitud(solicitud_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        _abrir(conn, date.today().isoformat(), False)
        s = repo.solicitud(conn, solicitud_id)
        if s is None:
            raise ErrorNegocio(404, 'NO_EXISTE', 'solicitud de drawback inexistente')
        return s


@router.post('/solicitudes/{solicitud_id}/resolucion')
def resolver(d: Resolucion, solicitud_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    """Aprobada por lo solicitado: sin asiento. Aprobada por menos o rechazada: el documento RDB extorna la diferencia de la provisión
    (cargo 759903, abono 169902) y la descuenta de la cartera, al tipo de cambio de la solicitud."""
    with transaccion(token) as conn:
        _abrir(conn, d.fecha.isoformat())
        s = repo.solicitud(conn, solicitud_id)
        if s is None:
            raise ErrorNegocio(404, 'NO_EXISTE', 'solicitud de drawback inexistente')
        if s['estado'] != 'numerada':
            raise ErrorNegocio(409, 'ESTADO', f"la solicitud {s['solicitud']} ya está {s['estado']}")
        if d.fecha.isoformat() < s['fecha']:
            raise ErrorNegocio(422, 'DATOS', f"la resolución es anterior a la numeración ({s['fecha']})")
        aprobado = d.aprobado if d.estado == 'aprobada' else Decimal('0.00')
        if aprobado > s['restitucion']:
            raise ErrorNegocio(422, 'DATOS', f"lo aprobado (US$ {aprobado}) supera lo solicitado (US$ {s['restitucion']})")
        menos_usd = s['restitucion'] - aprobado
        ajuste = None
        if menos_usd > 0:
            soles = (Decimal(s['soles']) - (aprobado * s['tipo_cambio']).quantize(C2, ROUND_HALF_UP)) if aprobado else Decimal(s['soles'])
            ajuste = repo.crear_ajuste(conn, d.fecha.isoformat(), repo.tercero(conn, SUNAT_RUC))
            texto = 'rechazo' if d.estado == 'rechazada' else 'aprobación parcial'
            _, r = eventos.publicar(conn, 'comercial.drawback_ajuste', ajuste, {
                'menor': format(soles, 'f'), 'documento_cancelado': solicitud_id, 'glosa': f"Drawback {s['solicitud']}: {texto} ({d.resolucion})"[:200],
                'cartera': {'clase': 'drawback', 'lado': 'cobrar', 'tercero_id': repo.tercero(conn, SUNAT_RUC), 'comprobante': f"RES {d.resolucion}"[:40],
                            'fecha': d.fecha.isoformat(), 'moneda': 'PEN', 'total': format(soles, 'f'), 'signo': -1, 'referencia_id': solicitud_id}},
                d.fecha.isoformat(), solo=('contabilidad', 'tesoreria'))
            if 'contabilidad' in r and r['contabilidad']['asiento_id'] is None:
                raise ErrorNegocio(409, 'SIN_ASIENTO', 'el ajuste del drawback no genera asiento con la plantilla vigente')
        repo.resolver(conn, solicitud_id, {'estado': d.estado, 'fecha': d.fecha.isoformat(), 'resolucion': d.resolucion, 'aprobado': aprobado, 'ajuste_id': ajuste})
        return repo.solicitud(conn, solicitud_id)
