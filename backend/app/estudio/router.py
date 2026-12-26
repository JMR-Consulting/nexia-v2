"""Estudio contable (D-216, Pablo 12/12): la edición Contable organiza la cartera de clientes del estudio y controla sus declaraciones.
Cada cliente tiene su régimen y sus obligaciones mensuales (PDT 621 IGV-Renta, PLAME); el vencimiento sale del cronograma de SUNAT por el
último dígito del RUC (o el de buenos contribuyentes). El panel del mes da el estado de cada declaración: presentada, presentada fuera de
plazo, pendiente, por vencer (tres días hábiles o menos) o vencida. Las tareas del equipo y los vencimientos forman el calendario."""
import calendar as calendario_mes
import re
from datetime import date
from decimal import Decimal
from typing import Literal

from fastapi import APIRouter, Depends, Path, Query
from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.comun import calendario
from app.comun.cronograma import ANEXO, OBLIGACION, POR_VENCER, grupo
from app.comun.errores import ErrorNegocio
from app.comun.ruc import ruc_valido
from app.comun.sesion import token_actual
from app.config import configuracion
from app.db import transaccion
from app.estudio import repositorio as repo
from app.plataforma import eventos

router = APIRouter(prefix='/api/estudio', tags=['estudio'])
UUID_RE = r'^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$'
PERIODO_RE = r'^[0-9]{4}-(0[1-9]|1[0-2])$'
CARTERA, DECLARAR = 'estudio.cartera.administrar', 'estudio.declaracion.registrar'


class Estricto(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)


def _abrir(conn, permiso: str | None) -> None:
    if not eventos.habilitado(conn, 'estudio', date.today().isoformat()):
        raise ErrorNegocio(403, 'MODULO', 'la empresa no tiene contratado el módulo Estudio contable')
    if permiso:
        repo.exigir_permiso(conn, permiso)


def _existe(x, que: str):
    if x is None:
        raise ErrorNegocio(404, 'NO_EXISTE', f'{que} inexistente')
    return x


def _periodo_siguiente(p: str, n: int = 1) -> str:
    m = int(p[:4]) * 12 + int(p[5:]) - 1 + n
    return f'{m // 12}-{m % 12 + 1:02d}'


def _responsable(conn, correo: str | None) -> str | None:
    if correo is None:
        return None
    return _existe(repo.usuario(conn, correo), 'usuario del estudio')['id']


@router.get('/cronograma')
def cronograma(anio: int = Query(ge=2020, le=2100), anexo: Literal['I', 'II'] = 'I', token: str = Depends(token_actual)):
    """Cronograma de SUNAT del ejercicio por último dígito del RUC: Anexo I (obligaciones mensuales) o Anexo II (registros electrónicos)."""
    with transaccion(token) as conn:
        _abrir(conn, None)
        return repo.cronograma(conn, anio, anexo)


# ---- clientes ----
class Cliente(Estricto):
    regimen: Literal['general', 'mype', 'especial', 'nrus']
    buen_contribuyente: bool = False
    obligaciones: list[Literal['igv_renta', 'plame', 'registros']] = Field(min_length=1, max_length=3)
    responsable: str | None = Field(default=None, min_length=5, max_length=120, pattern=r'^[^@\s]+@[^@\s]+\.[^@\s]+$')
    honorario: Decimal | None = Field(default=None, gt=0, max_digits=12, decimal_places=2)

    @model_validator(mode='after')
    def coherente(self):
        if len(set(self.obligaciones)) != len(self.obligaciones):
            raise ValueError('una obligación se indica una sola vez')
        if self.regimen == 'nrus' and 'igv_renta' in self.obligaciones:
            raise ValueError('el Nuevo RUS paga su cuota: no presenta el PDT 621')
        if self.regimen == 'nrus' and 'registros' in self.obligaciones:
            raise ValueError('el Nuevo RUS no lleva registros electrónicos')
        return self


class ClienteNuevo(Cliente):
    ruc: str = Field(pattern=r'^(10|15|17|20)[0-9]{9}$')
    nombre: str | None = Field(default=None, min_length=3, max_length=200)


class ClienteCambio(Cliente):
    activo: bool = True


def _datos(conn, d: Cliente) -> dict:
    return {'regimen': d.regimen, 'buen_contribuyente': d.buen_contribuyente, 'obligaciones': list(d.obligaciones),
            'responsable_id': _responsable(conn, d.responsable), 'honorario': d.honorario}


@router.get('/clientes')
def listar_clientes(activo: bool | None = None, token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        _abrir(conn, None)
        return repo.clientes(conn, activo)


@router.post('/clientes', status_code=201)
def crear_cliente(d: ClienteNuevo, token: str = Depends(token_actual)):
    """El cliente se toma de los terceros por su RUC; si no existe, se registra con el nombre que se indique."""
    if not ruc_valido(d.ruc):
        raise ErrorNegocio(422, 'DATOS', f'el RUC {d.ruc} no es válido: revise el dígito verificador')
    with transaccion(token) as conn:
        _abrir(conn, CARTERA)
        t = repo.tercero(conn, d.ruc)
        if t is None:
            if d.nombre is None:
                raise ErrorNegocio(422, 'DATOS', f'el RUC {d.ruc} no está en los terceros: indique la razón social')
            tid = repo.crear_tercero(conn, d.ruc, d.nombre)
        else:
            tid = t['id']
            if repo.cliente(conn, tid):
                raise ErrorNegocio(409, 'EXISTE', f"{t['nombre']} ya es cliente del estudio")
        repo.guardar_cliente(conn, tid, _datos(conn, d), True)
        return repo.cliente(conn, tid)


@router.put('/clientes/{cliente_id}')
def cambiar_cliente(d: ClienteCambio, cliente_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        _abrir(conn, CARTERA)
        _existe(repo.cliente(conn, cliente_id), 'cliente del estudio')
        repo.guardar_cliente(conn, cliente_id, {**_datos(conn, d), 'activo': d.activo}, False)
        return repo.cliente(conn, cliente_id)


# ---- declaraciones ----
class Declaracion(Estricto):
    obligacion: Literal['igv_renta', 'plame', 'registros']
    periodo: str = Field(pattern=PERIODO_RE)
    presentada: date
    numero_orden: str = Field(pattern=r'^[0-9]{6,12}$')
    pagado: Decimal = Field(ge=0, max_digits=14, decimal_places=2)


def _vence(conn, c: dict, obligacion: str, periodo: str):
    p = repo.prorrogas(conn, [periodo]).get((c['id'], obligacion, periodo))
    v = p['vence'] if p else repo.vencimientos(conn, [periodo]).get((ANEXO[obligacion], periodo, grupo(c['ruc'], c['buen_contribuyente'])))
    return v.isoformat() if v else None


@router.post('/clientes/{cliente_id}/declaraciones', status_code=201)
def declarar(d: Declaracion, cliente_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    """Registra la presentación con el número de orden de la constancia de SUNAT; se marca fuera de plazo si es posterior al vencimiento."""
    with transaccion(token) as conn:
        _abrir(conn, DECLARAR)
        c = _existe(repo.cliente(conn, cliente_id), 'cliente del estudio')
        if d.obligacion not in c['obligaciones']:
            raise ErrorNegocio(422, 'DATOS', f"{c['nombre']} no tiene la obligación {OBLIGACION[d.obligacion]}")
        if d.presentada.isoformat()[:7] <= d.periodo:
            raise ErrorNegocio(422, 'DATOS', f'la declaración de {d.periodo} se presenta desde el mes siguiente')
        if d.presentada > date.today():
            raise ErrorNegocio(422, 'DATOS', 'la fecha de presentación no puede ser futura')
        ya = repo.declarada(conn, cliente_id, d.obligacion, d.periodo)
        if ya:
            raise ErrorNegocio(409, 'EXISTE', f"{OBLIGACION[d.obligacion]} de {d.periodo} ya está presentada (orden {ya['numero_orden']} del {ya['presentada']})")
        repo.registrar_declaracion(conn, cliente_id, {**d.model_dump(), 'presentada': d.presentada.isoformat()})
        vence = _vence(conn, c, d.obligacion, d.periodo)
        return {'cliente_id': cliente_id, 'obligacion': d.obligacion, 'periodo': d.periodo, 'presentada': d.presentada.isoformat(),
                'numero_orden': d.numero_orden, 'pagado': d.pagado, 'vence': vence,
                'estado': 'presentada_tarde' if vence and d.presentada.isoformat() > vence else 'presentada'}


def _estado(vence: date | None, dec: dict | None, hoy: date) -> str:
    if dec:
        return 'presentada_tarde' if vence and dec['presentada'] > vence else 'presentada'
    if vence is None:
        return 'sin_cronograma'
    if hoy > vence:
        return 'vencida'
    return 'por_vencer' if calendario.habiles_entre(hoy, vence) <= POR_VENCER else 'pendiente'


def _panel(conn, periodos: list[str], hoy: date, empresa: str | None = None) -> list[dict]:
    venc, decl, pror = repo.vencimientos(conn, periodos), repo.declaraciones(conn, periodos, empresa), repo.prorrogas(conn, periodos, empresa)
    r = []
    for c in repo.clientes(conn, True, empresa):
        g = grupo(c['ruc'], c['buen_contribuyente'])
        for p in periodos:
            for o in c['obligaciones']:
                pr = pror.get((c['id'], o, p))
                v, x = pr['vence'] if pr else venc.get((ANEXO[o], p, g)), decl.get((c['id'], o, p))
                r.append({'cliente_id': c['id'], 'ruc': c['ruc'], 'cliente': c['nombre'], 'responsable': c['responsable'], 'obligacion': o, 'periodo': p,
                          'vence': v.isoformat() if v else None, 'presentada': x['presentada'].isoformat() if x else None,
                          'numero_orden': x['numero_orden'] if x else None, 'estado': _estado(v, x, hoy), 'prorroga': pr['base_legal'] if pr else None})
    return r


@router.get('/panel')
def panel(periodo: str = Query(pattern=PERIODO_RE), al: date | None = None, token: str = Depends(token_actual)):
    """Estado de las declaraciones del periodo de todos los clientes activos, con el resumen por estado, los honorarios del mes y la cobranza
    de los honorarios por cliente: facturado, cobrado, por cobrar, vencido al corte y detracción pendiente de depósito (D-218)."""
    hoy = al or date.today()
    with transaccion(token) as conn:
        _abrir(conn, None)
        filas = _panel(conn, [periodo], hoy)
        estados = ('vencida', 'por_vencer', 'pendiente', 'presentada_tarde', 'presentada', 'sin_cronograma')
        clientes = repo.clientes(conn, True)
        return {'periodo': periodo, 'al': hoy.isoformat(), 'resumen': {e: sum(1 for x in filas if x['estado'] == e) for e in estados},
                'clientes': len(clientes), 'honorarios': sum((c['honorario'] for c in clientes if c['honorario']), Decimal('0.00')), 'declaraciones': filas,
                'cobranzas': repo.cobranzas(conn, hoy.isoformat())}   # D-218: honorarios facturados en Ventas y cobrados en Tesorería


@router.get('/calendario')
def ver_calendario(mes: str = Query(pattern=PERIODO_RE), al: date | None = None, token: str = Depends(token_actual)):
    """Lo que vence en el mes: las declaraciones del periodo anterior (y cualquier otra con vencimiento en el mes) y las tareas, por fecha."""
    hoy = al or date.today()
    with transaccion(token) as conn:
        _abrir(conn, None)
        items = [{'fecha': x['vence'], 'tipo': 'declaracion', 'cliente_id': x['cliente_id'], 'cliente': x['cliente'], 'responsable': x['responsable'],
                  'detalle': f"{OBLIGACION[x['obligacion']]} {x['periodo']}", 'estado': x['estado']}
                 for x in _panel(conn, [_periodo_siguiente(mes, -2), _periodo_siguiente(mes, -1)], hoy) if x['vence'] and x['vence'][:7] == mes]
        ultimo = f'{mes}-{calendario_mes.monthrange(int(mes[:4]), int(mes[5:]))[1]:02d}'
        items += [{'fecha': t['vence'], 'tipo': 'tarea', 'cliente_id': t['cliente_id'], 'cliente': t['cliente'], 'responsable': t['responsable'],
                   'detalle': t['titulo'], 'estado': 'hecha' if t['estado'] == 'hecha' else 'vencida' if date.fromisoformat(t['vence']) < hoy else 'pendiente'}
                  for t in repo.tareas(conn, None, None, f'{mes}-01', ultimo)]
        return sorted(items, key=lambda x: (x['fecha'], x['tipo'], x['cliente'] or '', x['detalle']))


# ---- tareas ----
class Tarea(Estricto):
    titulo: str = Field(min_length=3, max_length=120)
    detalle: str | None = Field(default=None, min_length=1, max_length=1000)
    cliente_id: str | None = Field(default=None, pattern=UUID_RE)
    responsable: str = Field(min_length=5, max_length=120, pattern=r'^[^@\s]+@[^@\s]+\.[^@\s]+$')
    vence: date


@router.get('/tareas')
def listar_tareas(estado: Literal['pendiente', 'hecha'] | None = None, responsable: str | None = Query(default=None, max_length=120),
                  token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        _abrir(conn, None)
        return repo.tareas(conn, estado, responsable, None, None)


@router.post('/tareas', status_code=201)
def crear_tarea(d: Tarea, token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        _abrir(conn, CARTERA)
        if d.cliente_id:
            _existe(repo.cliente(conn, d.cliente_id), 'cliente del estudio')
        i = repo.crear_tarea(conn, {'titulo': d.titulo, 'detalle': d.detalle, 'cliente_id': d.cliente_id,
                                    'responsable_id': _responsable(conn, d.responsable), 'vence': d.vence.isoformat()})
        return repo.tarea(conn, i)


@router.post('/tareas/{tarea_id}/hecha')
def completar(tarea_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        _abrir(conn, CARTERA)
        t = _existe(repo.tarea(conn, tarea_id), 'tarea')
        if t['estado'] == 'hecha':
            raise ErrorNegocio(409, 'ESTADO', f"la tarea ya está hecha desde el {t['hecha_en']}")
        repo.completar_tarea(conn, tarea_id, date.today().isoformat())
        return repo.tarea(conn, tarea_id)


# ---- clave SOL de los clientes (D-217, P-102) ----
class ClaveSol(Estricto):
    usuario_sol: str = Field(pattern=r'^[A-Za-z0-9]{3,20}$')
    clave_sol: str = Field(min_length=4, max_length=60)


def _estado_clave(c: dict, k: dict | None) -> dict:
    return {'cliente_id': c['id'], 'ruc': c['ruc'], 'cliente': c['nombre'], 'configurada': k is not None,
            'usuario_sol': k['usuario_sol'] if k else None, 'actualizado_en': k['actualizado_en'] if k else None}


@router.get('/claves-sol')
def claves_sol(token: str = Depends(token_actual)):
    """Qué clientes activos tienen su clave SOL registrada (para leer su buzón SOL y su casilla de SUNAFIL); nunca devuelve la clave."""
    with transaccion(token) as conn:
        _abrir(conn, None)
        k = repo.claves_sol(conn)
        return [_estado_clave(c, k.get(c['id'])) for c in repo.clientes(conn, True)]


@router.put('/clientes/{cliente_id}/clave-sol')
def guardar_clave_sol(d: ClaveSol, cliente_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    """Se guarda cifrada con la llave del servidor (NEXIA_CLAVE_CIFRADO, solo en Railway); se registra por la pantalla, nunca por el chat."""
    with transaccion(token) as conn:
        _abrir(conn, None)
        c = _existe(repo.cliente(conn, cliente_id), 'cliente del estudio')
        repo.guardar_clave_sol(conn, cliente_id, d.usuario_sol, d.clave_sol, configuracion().clave_cifrado)
        return _estado_clave(c, repo.claves_sol(conn).get(cliente_id))


# ---- prórrogas (D-219) ----
class Prorroga(Estricto):
    obligacion: Literal['igv_renta', 'plame', 'registros']
    periodo: str = Field(pattern=PERIODO_RE)
    vence: date
    base_legal: str = Field(min_length=5, max_length=200)


@router.put('/clientes/{cliente_id}/prorroga')
def prorrogar(d: Prorroga, cliente_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    """Vencimiento prorrogado del cliente para una obligación y periodo (zona de emergencia, facilidades por sector), con su base legal.
    La nueva fecha debe ser posterior a la del cronograma; volver a registrarla la reemplaza."""
    with transaccion(token) as conn:
        _abrir(conn, CARTERA)
        c = _existe(repo.cliente(conn, cliente_id), 'cliente del estudio')
        if d.obligacion not in c['obligaciones']:
            raise ErrorNegocio(422, 'DATOS', f"{c['nombre']} no tiene la obligación {OBLIGACION[d.obligacion]}")
        normal = repo.vencimientos(conn, [d.periodo]).get((ANEXO[d.obligacion], d.periodo, grupo(c['ruc'], c['buen_contribuyente'])))
        if normal is None:
            raise ErrorNegocio(422, 'DATOS', f'el periodo {d.periodo} no tiene cronograma de SUNAT cargado')
        if d.vence <= normal:
            raise ErrorNegocio(422, 'DATOS', f'la prórroga debe vencer después del {normal.isoformat()}, el vencimiento del cronograma')
        repo.prorrogar(conn, cliente_id, d.obligacion, d.periodo, d.vence.isoformat(), d.base_legal)
        return {'cliente_id': cliente_id, 'obligacion': d.obligacion, 'periodo': d.periodo, 'vence_cronograma': normal.isoformat(), 'vence': d.vence.isoformat(),
                'base_legal': d.base_legal}


# ---- D-256: avisos por correo y WhatsApp ----
class Telefono(Estricto):
    responsable: str = Field(min_length=5, max_length=120, pattern=r'^[^@\s]+@[^@\s]+\.[^@\s]+$')
    telefono: str = Field(pattern=r'^[1-9][0-9]{7,14}$')


class AvisoConfig(Estricto):
    por_correo: bool
    por_whatsapp: bool
    correos_generales: list[str] = Field(max_length=10)
    telefonos: list[Telefono] = Field(max_length=100)


def _config(conn) -> dict:
    return {**repo.aviso_config(conn), 'telefonos': [{'responsable': x['correo'], 'nombre': x['nombre'], 'telefono': x['telefono']} for x in repo.telefonos(conn)]}


@router.get('/avisos/configuracion')
def ver_avisos_config(token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        _abrir(conn, None)
        return _config(conn)


@router.put('/avisos/configuracion')
def cambiar_avisos_config(d: AvisoConfig, token: str = Depends(token_actual)):
    """Canales de aviso, correos para clientes sin responsable y el número de WhatsApp de cada responsable."""
    correo_re = r'^[^@\s]+@[^@\s]+\.[^@\s]+$'
    if any(not re.fullmatch(correo_re, c) or len(c) > 120 for c in d.correos_generales):
        raise ErrorNegocio(422, 'DATOS', 'un correo general no es válido')
    if len({c.lower() for c in d.correos_generales}) != len(d.correos_generales) or len({t.responsable.lower() for t in d.telefonos}) != len(d.telefonos):
        raise ErrorNegocio(422, 'DATOS', 'un correo o un responsable está repetido')
    with transaccion(token) as conn:
        _abrir(conn, CARTERA)
        lista = [{'usuario_id': _existe(repo.usuario(conn, t.responsable), 'usuario del estudio')['id'], 'telefono': t.telefono} for t in d.telefonos]
        repo.guardar_aviso_config(conn, {'por_correo': d.por_correo, 'por_whatsapp': d.por_whatsapp, 'correos_generales': [c.lower() for c in d.correos_generales]}, lista)
        return _config(conn)


@router.get('/avisos')
def ver_avisos(al: date | None = None, token: str = Depends(token_actual)):
    """Avisos del día por destinatario y canal, con los ya enviados marcados: lo que enviaría la tarea diaria."""
    from app.estudio import avisos
    hoy = al or date.today()
    with transaccion(token) as conn:
        _abrir(conn, None)
        ya = repo.enviados(conn)
        dest = avisos.destinatarios(avisos.calcular(conn, hoy), repo.aviso_config(conn), repo.telefonos(conn))
        return {'al': hoy.isoformat(), 'destinatarios': [
            {'canal': x['canal'], 'destinatario': x['destinatario'],
             'avisos': [{'cliente_id': a['cliente_id'], 'cliente': a['cliente'], 'obligacion': a['obligacion'], 'periodo': a['periodo'], 'vence': a['vence'],
                         'tipo': a['tipo'], 'enviado': (a['cliente_id'], a['obligacion'], a['periodo'], a['tipo'], x['canal'], x['destinatario']) in ya}
                        for a in x['avisos']]} for x in dest]}
