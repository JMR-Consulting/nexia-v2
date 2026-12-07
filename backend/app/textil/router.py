"""NEXIA Textil, bloques X.1 a X.3 (D-150 a D-152): ingreso de hilo por lote, partida, envío a tejeduría y rollos crudos auditados.

El control es por partida y siempre en kilos; el hilo, además, por lote. Cada salto de la partida lleva su guía de remisión y va a planta
o a un taller tercero con RUC. Las tolerancias de merma por etapa se llevan en tabla (tejido hasta 1.5 %, teñido de 6 % a 15 %)."""
from datetime import date
from decimal import Decimal
from typing import Literal

from fastapi import APIRouter, Depends, Path, Query
from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.comun.errores import ErrorNegocio
from app.comun.sesion import token_actual
from app.db import transaccion
from app.plataforma import eventos
from app.textil import repositorio as repo

router = APIRouter(prefix='/api/textil', tags=['textil'])
UUID_RE = r'^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$'
RUC = r'^(10|15|17|20)[0-9]{9}$'
GUIA = r'^[A-Za-z0-9]{1,4}-[0-9]{1,8}$'
KILOS = dict(gt=0, max_digits=12, decimal_places=3)


class Estricto(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)


class IngresoHilo(Estricto):
    fecha: date
    guia: str = Field(pattern=GUIA)
    ruc_remitente: str = Field(pattern=RUC)
    dueno: Literal['propio', 'cliente']
    item_id: str = Field(pattern=UUID_RE)
    lote: str = Field(min_length=1, max_length=40)
    bultos: int = Field(ge=1, le=100000)
    conos: int | None = Field(default=None, ge=1, le=1000000)
    peso_bruto: Decimal = Field(**KILOS)
    tara: Decimal = Field(default=Decimal('0'), ge=0, max_digits=12, decimal_places=3)

    @model_validator(mode='after')
    def neto_positivo(self):
        self.guia, self.lote = self.guia.upper(), self.lote.upper()
        if self.tara >= self.peso_bruto:
            raise ValueError('la tara no puede ser igual o mayor que el peso bruto')
        return self


class LoteKilos(Estricto):
    lote_id: str = Field(pattern=UUID_RE)
    kilos: Decimal = Field(**KILOS)


class Partida(Estricto):
    fecha: date
    dueno: Literal['propio', 'cliente']
    ruc_cliente: str | None = Field(default=None, pattern=RUC)
    descripcion: str = Field(min_length=2, max_length=120)
    tipo_tejido: str = Field(min_length=2, max_length=40)
    galga: int | None = Field(default=None, ge=5, le=60)
    diametro: int | None = Field(default=None, ge=5, le=60)
    densidad: Decimal | None = Field(default=None, gt=0, max_digits=7, decimal_places=2)
    ancho: Decimal | None = Field(default=None, gt=0, max_digits=7, decimal_places=2)
    prenda: str | None = Field(default=None, min_length=2, max_length=80)
    color: str | None = Field(default=None, min_length=2, max_length=60)
    lotes: list[LoteKilos] = Field(min_length=1, max_length=50)

    @model_validator(mode='after')
    def coherente(self):
        if (self.dueno == 'cliente') != (self.ruc_cliente is not None):
            raise ValueError('la partida del cliente lleva su RUC; la propia, no')
        if len({x.lote_id.lower() for x in self.lotes}) < len(self.lotes):
            raise ValueError('cada lote va una sola vez en la partida')
        return self


class Envio(Estricto):
    fecha: date
    etapa: Literal['tejido', 'tenido', 'lavado'] = 'tejido'
    guia: str = Field(pattern=GUIA)
    destino: Literal['planta', 'tercero']
    ruc_taller: str | None = Field(default=None, pattern=RUC)
    kilos: Decimal = Field(**KILOS)
    clase: str = Field(default='general', min_length=2, max_length=30)      # de la tabla de tolerancias (D-153)
    color: str | None = Field(default=None, min_length=2, max_length=60)    # color aprobado, solo al teñir
    ruc_origen: str | None = Field(default=None, pattern=RUC)               # taller anterior que despacha directo; vacío: almacén del dueño
    precio_kilo: Decimal | None = Field(default=None, gt=0, max_digits=12, decimal_places=4)  # pactado con el tercero, por kilo recibido (D-154)

    @model_validator(mode='after')
    def taller(self):
        self.guia, self.clase = self.guia.upper(), self.clase.lower()
        if (self.destino == 'tercero') != (self.ruc_taller is not None):
            raise ValueError('a tercero va con el RUC del taller; a planta, sin él')
        if (self.etapa == 'tenido') != (self.color is not None):
            raise ValueError('el envío a teñir lleva el color aprobado; a tejer o lavar, no')
        if self.precio_kilo is not None and self.destino != 'tercero':
            raise ValueError('el precio por kilo se pacta con un taller tercero')
        if self.etapa == 'tejido' and self.ruc_origen is not None:
            raise ValueError('el hilo sale a tejer desde el almacén, sin taller de origen')
        return self


class Tolerancia(Estricto):
    etapa: Literal['tejido', 'tenido', 'lavado']
    clase: str = Field(default='general', min_length=2, max_length=30)
    minima: Decimal = Field(ge=0, max_digits=5, decimal_places=2)
    maxima: Decimal = Field(ge=0, lt=50, max_digits=5, decimal_places=2)

    @model_validator(mode='after')
    def rango(self):
        self.clase = self.clase.lower()
        if self.maxima < self.minima:
            raise ValueError('la tolerancia máxima no puede ser menor que la mínima')
        return self


class Tolerancias(Estricto):
    reglas: list[Tolerancia] = Field(max_length=60)

    @model_validator(mode='after')
    def sin_repetir(self):
        claves = [(r.etapa, r.clase) for r in self.reglas]
        if len(set(claves)) < len(claves):
            raise ValueError('cada etapa y clase va una sola vez')
        return self


NUMERO_ROLLO = r'^[A-Za-z0-9-]{1,20}$'
ETAPA = {'tejido': 'tejido', 'tenido': 'teñido', 'lavado': 'lavado'}
VERBO = {'tejido': 'tejer', 'tenido': 'teñir', 'lavado': 'lavar'}
QUE_ENVIA = {'tejido': 'hilo por enviar a tejer', 'tenido': 'crudo apto por enviar a teñir', 'lavado': 'tela por enviar a lavar'}
ESTADO_TXT = {'abierta': 'abierta', 'en_proceso': 'en proceso', 'liquidada': 'liquidada', 'anulada': 'anulada'}
ANTERIOR = {'tenido': ('tejido',), 'lavado': ('tenido', 'tejido')}
QUE_SALE = {'tejido': 'hilo', 'tenido': 'crudo', 'lavado': 'tela'}
QUE_VUELVE = {'tejido': 'crudo', 'tenido': 'tela teñida', 'lavado': 'tela lavada'}
NC = r'^[A-Za-z0-9]{4}-[0-9]{1,8}$'


class Rollo(Estricto):
    numero: str = Field(pattern=NUMERO_ROLLO)
    kilos: Decimal = Field(gt=0, lt=1000, max_digits=12, decimal_places=3)


class Recepcion(Estricto):
    fecha: date
    etapa: Literal['tejido', 'tenido', 'lavado'] = 'tejido'
    guia: str = Field(pattern=GUIA)
    destino: Literal['planta', 'tercero']
    ruc_taller: str | None = Field(default=None, pattern=RUC)
    cierra: bool = False
    rollos: list[Rollo] = Field(default_factory=list, max_length=500)       # el crudo, rollo por rollo
    kilos: Decimal | None = Field(default=None, **KILOS)                     # la tela teñida o lavada, en total
    segunda: Decimal | None = Field(default=None, **KILOS)                   # de esos kilos, los teñidos de segunda (D-183)

    @model_validator(mode='after')
    def coherente(self):
        self.guia = self.guia.upper()
        for r in self.rollos:
            r.numero = r.numero.upper()
        if (self.destino == 'tercero') != (self.ruc_taller is not None):
            raise ValueError('de tercero viene con el RUC del taller; de planta, sin él')
        if self.etapa == 'tejido' and (not self.rollos or self.kilos is not None):
            raise ValueError('el crudo se recibe rollo por rollo, sin kilos totales')
        if self.etapa != 'tejido' and (self.rollos or self.kilos is None):
            raise ValueError('la tela teñida o lavada se recibe con sus kilos totales, sin rollos')
        if len({r.numero for r in self.rollos}) < len(self.rollos):
            raise ValueError('cada número de rollo va una sola vez')
        if self.segunda is not None and (self.etapa != 'tenido' or self.segunda > self.kilos):
            raise ValueError('la segunda es parte de los kilos recibidos del teñido')
        return self


class Defecto(Estricto):
    codigo: str = Field(pattern=r'^[A-Za-z0-9]{1,10}$')
    nombre: str = Field(min_length=2, max_length=60)

    @model_validator(mode='after')
    def mayusculas(self):
        self.codigo = self.codigo.upper()
        return self


class TablaDefectos(Estricto):
    defectos: list[Defecto] = Field(max_length=100)

    @model_validator(mode='after')
    def sin_repetir(self):
        if len({d.codigo for d in self.defectos}) < len(self.defectos):
            raise ValueError('cada código de defecto va una sola vez')
        return self


class DefectoRollo(Estricto):
    codigo: str = Field(pattern=r'^[A-Za-z0-9]{1,10}$')
    cantidad: int = Field(ge=1, le=999)


class Auditoria(Estricto):
    dictamen: Literal['conforme', 'observado', 'rechazado']
    defectos: list[DefectoRollo] = Field(default_factory=list, max_length=50)
    observacion: str | None = Field(default=None, min_length=2, max_length=200)

    @model_validator(mode='after')
    def sustentado(self):
        for d in self.defectos:
            d.codigo = d.codigo.upper()
        if len({d.codigo for d in self.defectos}) < len(self.defectos):
            raise ValueError('cada defecto va una sola vez en el rollo')
        if self.dictamen != 'conforme' and not self.defectos:
            raise ValueError('el rollo observado o rechazado lleva los defectos encontrados')
        return self


class Reclamo(Estricto):
    nota_credito: str = Field(pattern=NC)
    descuento: Decimal = Field(ge=0, max_digits=12, decimal_places=2)

    @model_validator(mode='after')
    def mayusculas(self):
        self.nota_credito = self.nota_credito.upper()
        return self


def _abrir(conn, fecha: str, permiso: bool = True) -> None:
    if not eventos.habilitado(conn, 'textil', fecha):
        raise ErrorNegocio(403, 'MODULO', 'la empresa no tiene contratado el módulo Textil')
    if permiso:
        repo.exigir_permiso(conn)


def _existe(x: dict | None, que: str) -> dict:
    if x is None:
        raise ErrorNegocio(404, 'NO_EXISTE', f'{que} inexistente')
    return x


def _tercero(conn, ruc: str, rol: str) -> dict:
    t = repo.tercero(conn, ruc)
    if t is None:
        raise ErrorNegocio(422, 'DATOS', f'el {rol} con RUC {ruc} no está registrado en Terceros')
    return t


# ---- X.1: ingreso de hilo por lote ----
@router.post('/hilos', status_code=201)
def ingresar_hilo(d: IngresoHilo, token: str = Depends(token_actual)):
    """El hilo entra con su guía de remisión por lote: peso bruto, tara y neto en kilos."""
    with transaccion(token) as conn:
        _abrir(conn, d.fecha.isoformat())
        t = _tercero(conn, d.ruc_remitente, 'proveedor o cliente')
        h = _existe(repo.hilo(conn, d.item_id), 'hilo')
        if h['tipo'] != 'hilo':
            raise ErrorNegocio(422, 'DATOS', f"el ítem {h['codigo']} no es un hilo")
        previo = repo.lote_repetido(conn, t['id'], d.guia, d.lote)
        if previo:
            raise ErrorNegocio(409, 'DUPLICADO', f'el lote {d.lote} de la guía {d.guia} ya ingresó en {previo}')
        datos = d.model_dump(exclude={'ruc_remitente'})
        datos.update(fecha=d.fecha.isoformat(), tercero_id=t['id'])
        return repo.lote(conn, repo.crear_lote(conn, datos))


@router.get('/hilos')
def listar_hilos(item_id: str | None = Query(default=None, pattern=UUID_RE), con_saldo: bool = False, token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        _abrir(conn, date.today().isoformat(), permiso=False)
        return repo.lotes(conn, item_id, con_saldo)


@router.get('/hilos/{lote_id}')
def ver_hilo(lote_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        _abrir(conn, date.today().isoformat(), permiso=False)
        return _existe(repo.lote(conn, lote_id), 'lote de hilo')


# ---- X.2: partida y envío a tejeduría ----
@router.post('/partidas', status_code=201)
def crear_partida(d: Partida, token: str = Depends(token_actual)):
    """La partida toma kilos de uno o más lotes de hilo del mismo dueño y lleva la especificación de la tela."""
    with transaccion(token) as conn:
        _abrir(conn, d.fecha.isoformat())
        cliente = _tercero(conn, d.ruc_cliente, 'cliente') if d.ruc_cliente else None
        for x in d.lotes:
            lote = _existe(repo.lote(conn, x.lote_id), 'lote de hilo')
            if lote['dueno'] != d.dueno or (cliente and lote['ruc'] != d.ruc_cliente):
                raise ErrorNegocio(422, 'DATOS', f"el lote {lote['lote']} ({lote['registro']}) es de otro dueño: una partida usa hilo de su mismo dueño")
            if x.kilos > lote['saldo']:
                raise ErrorNegocio(422, 'DATOS', f"del lote {lote['lote']} ({lote['registro']}) quedan {lote['saldo']} kg")
        datos = d.model_dump(exclude={'ruc_cliente', 'lotes'})
        datos.update(fecha=d.fecha.isoformat(), cliente_id=cliente['id'] if cliente else None)
        return repo.partida(conn, repo.crear_partida(conn, datos, [x.model_dump() for x in d.lotes]))


@router.get('/partidas')
def listar_partidas(estado: Literal['abierta', 'en_proceso', 'liquidada', 'anulada'] | None = None, token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        _abrir(conn, date.today().isoformat(), permiso=False)
        return repo.partidas(conn, estado)


@router.get('/partidas/{partida_id}')
def ver_partida(partida_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        _abrir(conn, date.today().isoformat(), permiso=False)
        return _existe(repo.partida(conn, partida_id), 'partida')


@router.post('/partidas/{partida_id}/envios', status_code=201)
def enviar(d: Envio, partida_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    """La partida sale a un proceso, en planta o a un taller tercero, con su guía y en una o varias guías: el hilo a tejer, el crudo apto a teñir con
    el color aprobado y la tela teñida (o la cruda, si no se tiñe) a lavar. La clase elige la tolerancia de merma (D-153)."""
    with transaccion(token) as conn:
        _abrir(conn, d.fecha.isoformat())
        p = _existe(repo.partida(conn, partida_id), 'partida')
        if p['estado'] not in ('abierta', 'en_proceso'):
            raise ErrorNegocio(409, 'ESTADO', f"la partida {p['registro']} está {p['estado']}")
        if d.fecha < date.fromisoformat(p['fecha']):
            raise ErrorNegocio(422, 'DATOS', 'el envío no puede ser anterior a la partida')
        pendiente = repo.disponible(conn, partida_id, d.etapa)
        if d.kilos > pendiente:
            raise ErrorNegocio(422, 'DATOS', f"de la partida {p['registro']} quedan {pendiente} kg de {QUE_ENVIA[d.etapa]}")
        if repo.guia_usada(conn, partida_id, 'envio', d.guia):
            raise ErrorNegocio(409, 'DUPLICADO', f'la guía {d.guia} ya está registrada en la partida')
        if d.etapa != 'tejido' and d.clase not in repo.clases_tolerancia(conn, d.etapa):
            raise ErrorNegocio(422, 'DATOS', f"la clase {d.clase} no está en la tabla de tolerancias de {ETAPA[d.etapa]}")
        taller = _tercero(conn, d.ruc_taller, 'taller')['id'] if d.ruc_taller else None
        origen = _tercero(conn, d.ruc_origen, 'taller de origen')['id'] if d.ruc_origen else None
        if origen and origen not in repo.talleres_que_devolvieron(conn, partida_id, ANTERIOR[d.etapa]):
            raise ErrorNegocio(422, 'DATOS', f"el taller {d.ruc_origen} no devolvió tela de la partida {p['registro']} en {' ni '.join(ETAPA[e] for e in ANTERIOR[d.etapa])}")
        repo.mover(conn, partida_id, {'etapa': d.etapa, 'tipo': 'envio', 'fecha': d.fecha.isoformat(), 'guia': d.guia, 'destino': d.destino,
                                      'tercero_id': taller, 'kilos': d.kilos, 'clase': d.clase, 'color': d.color, 'origen_id': origen,
                                      'precio_kilo': d.precio_kilo})
        return repo.partida(conn, partida_id)


# ---- Tolerancias de merma por etapa ----
@router.get('/tolerancias')
def ver_tolerancias(token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        _abrir(conn, date.today().isoformat(), permiso=False)
        return repo.tolerancias(conn)


@router.put('/tolerancias')
def cambiar_tolerancias(d: Tolerancias, token: str = Depends(token_actual)):
    """Merma admitida por etapa (tejido, teñido, lavado) y clase (p. ej. general, oscuro); lo que pase el máximo es merma anormal."""
    with transaccion(token) as conn:
        _abrir(conn, date.today().isoformat())
        repo.reemplazar_tolerancias(conn, [r.model_dump() for r in d.reglas])
        return repo.tolerancias(conn)


# ---- X.3: rollos crudos, auditoría por defectos y merma de tejido (D-152) ----
@router.get('/defectos')
def ver_defectos(token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        _abrir(conn, date.today().isoformat(), permiso=False)
        return repo.defectos(conn)


@router.put('/defectos')
def cambiar_defectos(d: TablaDefectos, token: str = Depends(token_actual)):
    """Tabla de defectos del auditor. Un defecto ya anotado en algún rollo no se quita (solo se le cambia el nombre)."""
    with transaccion(token) as conn:
        _abrir(conn, date.today().isoformat(), permiso=False)
        repo.exigir_auditor(conn)
        usados = repo.defectos_en_uso(conn, [x.codigo for x in d.defectos])
        if usados:
            raise ErrorNegocio(409, 'EN_USO', f"no se puede quitar {', '.join(usados)}: ya está anotado en rollos auditados")
        repo.reemplazar_defectos(conn, [x.model_dump() for x in d.defectos])
        return repo.defectos(conn)


@router.post('/partidas/{partida_id}/recepciones', status_code=201)
def recibir_crudo(d: Recepcion, partida_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    """El taller devuelve la partida con su guía: la tejeduría en rollos crudos pesados uno por uno; la tintorería y la lavandería, la tela en kilos.
    La última recepción cierra el proceso en ese taller y deja la merma (enviado menos recibido) frente a la tolerancia de su clase."""
    with transaccion(token) as conn:
        _abrir(conn, d.fecha.isoformat())
        p = _existe(repo.partida(conn, partida_id), 'partida')
        if p['estado'] not in ('abierta', 'en_proceso'):
            raise ErrorNegocio(409, 'ESTADO', f"la partida {p['registro']} está {p['estado']}")
        if d.fecha < date.fromisoformat(p['fecha']):
            raise ErrorNegocio(422, 'DATOS', 'la recepción no puede ser anterior a la partida')
        taller = _tercero(conn, d.ruc_taller, 'taller')['id'] if d.ruc_taller else None
        quien = f'el taller {d.ruc_taller}' if taller else 'la planta'
        a_quien = f'al taller {d.ruc_taller}' if taller else 'a la planta'
        if taller not in repo.talleres_enviados(conn, partida_id, d.etapa):
            raise ErrorNegocio(422, 'DATOS', f"la partida {p['registro']} no se envió a {VERBO[d.etapa]} {a_quien}")
        t = repo.recepcion_etapa(conn, partida_id, d.etapa, taller)
        if t['cerrado']:
            raise ErrorNegocio(409, 'ESTADO', f"el {ETAPA[d.etapa]} de la partida {p['registro']} en {quien} ya está cerrado")
        if repo.guia_usada(conn, partida_id, 'recepcion', d.guia):
            raise ErrorNegocio(409, 'DUPLICADO', f'la guía {d.guia} ya está registrada en la partida')
        if (d.etapa in ('tejido', 'tenido') and taller and repo.configuracion(conn)['visto_bueno_despacho']
                and not repo.tiene_visto_bueno(conn, partida_id, d.etapa, taller)):
            raise ErrorNegocio(409, 'VISTO_BUENO', f"el {ETAPA[d.etapa]} de la partida {p['registro']} en el taller {d.ruc_taller} no tiene el visto bueno de calidad: "
                                                   'el taller no despacha sin él')
        repetidos = repo.rollos_repetidos(conn, partida_id, [r.numero for r in d.rollos])
        if repetidos:
            raise ErrorNegocio(409, 'DUPLICADO', f"los rollos {', '.join(repetidos)} ya están registrados en la partida")
        kilos = sum(r.kilos for r in d.rollos) if d.etapa == 'tejido' else d.kilos
        if t['recibido'] + kilos > t['enviado']:
            raise ErrorNegocio(422, 'DATOS', f"se enviaron {t['enviado']} kg de {QUE_SALE[d.etapa]} {a_quien} y con esta guía se recibirían "
                                             f"{t['recibido'] + kilos} kg de {QUE_VUELVE[d.etapa]}")
        repo.recibir(conn, partida_id, {'etapa': d.etapa, 'fecha': d.fecha.isoformat(), 'guia': d.guia, 'destino': d.destino, 'tercero_id': taller, 'kilos': kilos,
                                        'cierra': d.cierra}, [r.model_dump() for r in d.rollos], d.segunda)
        return repo.partida(conn, partida_id)


def _rollo_vigente(conn, rollo_id: str) -> dict:
    r = _existe(repo.rollo(conn, rollo_id), 'rollo')
    estado = repo.partida(conn, r['partida_id'])['estado']
    if estado not in ('abierta', 'en_proceso'):
        raise ErrorNegocio(409, 'ESTADO', f'la partida del rollo {r["numero"]} está {estado}')
    return r


@router.put('/rollos/{rollo_id}/auditoria')
def auditar_rollo(d: Auditoria, rollo_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    """El auditor califica el rollo con la tabla de defectos. El rechazado de un taller tercero queda en reclamo; el de planta, por reponer."""
    with transaccion(token) as conn:
        _abrir(conn, date.today().isoformat(), permiso=False)
        repo.exigir_auditor(conn)
        r = _rollo_vigente(conn, rollo_id)
        if r['reclamo'] == 'atendido':
            raise ErrorNegocio(409, 'ESTADO', f"el reclamo del rollo {r['numero']} ya se atendió con la nota de crédito {r['nota_credito']}")
        faltan = sorted({x.codigo for x in d.defectos} - repo.codigos_defecto(conn))
        if faltan:
            raise ErrorNegocio(422, 'DATOS', f"{', '.join(faltan)} no está en la tabla de defectos")
        reclamo = 'pendiente' if d.dictamen == 'rechazado' and r['destino'] == 'tercero' else None
        repo.auditar(conn, rollo_id, d.dictamen, d.observacion, [x.model_dump() for x in d.defectos], reclamo)
        return repo.rollo(conn, rollo_id)


@router.put('/rollos/{rollo_id}/reclamo')
def atender_reclamo(d: Reclamo, rollo_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    """El taller atiende el reclamo del rollo rechazado con una nota de crédito por el descuento."""
    with transaccion(token) as conn:
        _abrir(conn, date.today().isoformat(), permiso=False)
        repo.exigir_auditor(conn)
        r = _rollo_vigente(conn, rollo_id)
        if r['reclamo'] != 'pendiente':
            raise ErrorNegocio(409, 'ESTADO', f"el rollo {r['numero']} no tiene un reclamo pendiente")
        repo.atender_reclamo(conn, rollo_id, d.nota_credito, d.descuento)
        return repo.rollo(conn, rollo_id)


@router.post('/partidas/{partida_id}/hilos', status_code=201)
def agregar_hilo(d: LoteKilos, partida_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    """Reposición: la partida toma más hilo de un lote de su mismo dueño para volver a tejer lo rechazado en planta."""
    with transaccion(token) as conn:
        _abrir(conn, date.today().isoformat())
        p = _existe(repo.partida(conn, partida_id), 'partida')
        if p['estado'] not in ('abierta', 'en_proceso'):
            raise ErrorNegocio(409, 'ESTADO', f"la partida {p['registro']} está {p['estado']}")
        lote = _existe(repo.lote(conn, d.lote_id), 'lote de hilo')
        if lote['dueno'] != p['dueno'] or (p['ruc_cliente'] and lote['ruc'] != p['ruc_cliente']):
            raise ErrorNegocio(422, 'DATOS', f"el lote {lote['lote']} ({lote['registro']}) es de otro dueño: una partida usa hilo de su mismo dueño")
        if d.kilos > lote['saldo']:
            raise ErrorNegocio(422, 'DATOS', f"del lote {lote['lote']} ({lote['registro']}) quedan {lote['saldo']} kg")
        repo.agregar_hilo(conn, partida_id, d.lote_id, d.kilos)
        return repo.partida(conn, partida_id)


# ---- X.5 y X.6: liquidación de la partida y control de la factura del taller (D-154) ----
class Liquidacion(Estricto):
    fecha: date
    item_id: str | None = Field(default=None, pattern=UUID_RE)              # la tela acabada propia, que entra a la 24
    almacen: str | None = Field(default=None, pattern=r'^[A-Z0-9_-]{2,20}$')
    metros: Decimal | None = Field(default=None, gt=0, max_digits=12, decimal_places=2)
    observacion: str | None = Field(default=None, min_length=2, max_length=300)
    segunda_item_id: str | None = Field(default=None, pattern=UUID_RE)      # D-191 (P-93): la tela de segunda, a su valor de realización
    valor_kilo_segunda: Decimal | None = Field(default=None, gt=0, max_digits=12, decimal_places=4)

    @model_validator(mode='after')
    def destino(self):
        if (self.item_id is None) != (self.almacen is None):
            raise ValueError('la tela propia entra con su ítem y su almacén')
        if (self.segunda_item_id is None) != (self.valor_kilo_segunda is None):
            raise ValueError('la tela de segunda entra con su ítem y su valor de realización por kilo')
        return self


def _resumen(x: dict) -> dict:
    """Kilos por etapa, mermas visibles (rollos rechazados) e invisibles (peso que se pierde en cada proceso), rendimiento y costo por kilo."""
    tejido, tenido, lavado = x['hilo'] - x['crudo'], x['tenido_enviado'] - x['tenido'], x['lavado_enviado'] - x['lavado']
    costo = {k: x[k] for k in ('material', 'mano_obra', 'servicio', 'cif_variable', 'cif_fijo')}
    total = sum(costo.values(), Decimal('0.00'))
    teorico = (Decimal(100000) / (x['densidad'] * x['ancho'])).quantize(Decimal('0.01')) if x['densidad'] and x['ancho'] else None
    return {'registro': x['registro'], 'fecha': x['fecha'], 'observacion': x['observacion'],
            'kilos': {'hilo': x['hilo'], 'crudo': x['crudo'], 'rechazado': x['rechazado'], 'apto': x['crudo'] - x['rechazado'],
                      'tenido_enviado': x['tenido_enviado'], 'tenido': x['tenido'], 'lavado_enviado': x['lavado_enviado'], 'lavado': x['lavado'],
                      'acabado': x['acabado']},
            'merma': {'tejido': tejido, 'tenido': tenido, 'lavado': lavado, 'invisible': tejido + tenido + lavado, 'visible': x['rechazado'],
                      'total': x['hilo'] - x['acabado'], 'total_pct': ((x['hilo'] - x['acabado']) * 100 / x['hilo']).quantize(Decimal('0.01'))},
            'rendimiento_pct': (x['acabado'] * 100 / x['hilo']).quantize(Decimal('0.01')),
            'metros': x['metros'], 'metros_kilo': (x['metros'] / x['acabado']).quantize(Decimal('0.01')) if x['metros'] else None, 'metros_kilo_teorico': teorico,
            'costo': {**costo, 'total': total}, 'costo_kilo': (total / x['acabado']).quantize(Decimal('0.0001')),
            'tela': {'item': x['tela'], 'almacen': x['almacen'], 'kilos': x['acabado'] - x['segunda'], 'costo': total - x['costo_segunda']} if x['tela'] else None,
            # D-191 (P-93): la segunda del teñido entra aparte a su valor de realización; el resto del costo queda en la tela de primera
            'segunda': {'item': x['tela_segunda'], 'kilos': x['segunda'], 'valor_kilo': x['valor_kilo_segunda'], 'costo': x['costo_segunda']} if x['tela_segunda'] else None}


@router.get('/partidas/{partida_id}/liquidacion')
def ver_liquidacion(partida_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        _abrir(conn, date.today().isoformat(), permiso=False)
        _existe(repo.partida(conn, partida_id), 'partida')
        return _resumen(_existe(repo.liquidacion(conn, partida_id), 'liquidación de la partida'))


@router.post('/partidas/{partida_id}/liquidacion', status_code=201)
def liquidar(d: Liquidacion, partida_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    """Liquidación de la partida con todos sus procesos cerrados: Costos cierra su objeto de costo y devuelve el costo real (hilo, servicios y
    costos de planta); toda la merma queda en el costo. La tela propia entra a la 24 al costo de la partida; la del cliente se devuelve y su
    servicio se factura en Ventas."""
    with transaccion(token) as conn:
        _abrir(conn, d.fecha.isoformat())
        p = _existe(repo.partida(conn, partida_id), 'partida')
        if p['estado'] != 'en_proceso':
            raise ErrorNegocio(409, 'ESTADO', f"la partida {p['registro']} está {ESTADO_TXT[p['estado']]}: se liquida en proceso")
        if (p['dueno'] == 'propio') != (d.item_id is not None):
            raise ErrorNegocio(422, 'DATOS', 'la tela propia entra al almacén con su ítem; la del cliente se devuelve y no entra')
        if (h := repo.disponible(conn, partida_id, 'tejido')) > 0:
            raise ErrorNegocio(409, 'PENDIENTE', f"quedan {h} kg de hilo de la partida sin enviar a tejer")
        abiertos = [f"{ETAPA[e]} en {g['taller'] or 'planta'}" for e in ETAPA for g in p[e] if not g['cerrado']]
        if abiertos:
            raise ErrorNegocio(409, 'PENDIENTE', f"faltan cerrar: {', '.join(abiertos)}")
        for e, sig in (('tejido', 'tenido'), ('tenido', 'lavado')):
            if p[sig] and (k := repo.disponible(conn, partida_id, sig)) > 0:
                raise ErrorNegocio(409, 'PENDIENTE', f"quedan {k} kg de {QUE_VUELVE[e]} sin enviar a {VERBO[sig]}")
        if sin := [r['numero'] for r in p['rollos'] if r['dictamen'] is None]:
            raise ErrorNegocio(409, 'PENDIENTE', f"faltan auditar los rollos {', '.join(sin[:10])}{'…' if len(sin) > 10 else ''}")
        if rec := [r['numero'] for r in p['rollos'] if r['reclamo'] == 'pendiente']:
            raise ErrorNegocio(409, 'PENDIENTE', f"tienen reclamo pendiente los rollos {', '.join(rec)}")
        if rec := [f"{ETAPA[r['etapa']]} de {r['taller']}" for r in p['reclamos_merma'] if r['nota_credito'] is None]:
            raise ErrorNegocio(409, 'PENDIENTE', f"falta acordar el descuento por la mayor merma de {', '.join(rec)}")
        suma = lambda e, tipo: sum((Decimal(g['enviado' if tipo == 'envio' else 'recibido']) for g in p[e]), Decimal('0.000'))
        k = {'hilo': suma('tejido', 'envio'), 'crudo': suma('tejido', 'recepcion'), 'rechazado': sum((Decimal(r['kilos']) for r in p['rollos']
             if r['dictamen'] == 'rechazado'), Decimal('0.000')), 'tenido_enviado': suma('tenido', 'envio'), 'tenido': suma('tenido', 'recepcion'),
             'lavado_enviado': suma('lavado', 'envio'), 'lavado': suma('lavado', 'recepcion')}
        k['acabado'] = k['lavado'] if p['lavado'] else k['tenido'] if p['tenido'] else k['crudo'] - k['rechazado']
        if k['acabado'] <= 0:
            raise ErrorNegocio(409, 'PENDIENTE', f"la partida {p['registro']} no tiene tela acabada que liquidar")
        if d.item_id:
            tela = _existe(repo.hilo(conn, d.item_id), 'ítem')
            if tela['tipo'] != 'tela':
                raise ErrorNegocio(422, 'DATOS', f"el ítem {tela['codigo']} no es una tela")
            if not eventos.habilitado(conn, 'almacenes', d.fecha.isoformat()):
                raise ErrorNegocio(409, 'MODULO', 'la tela propia entra a la 24 por Almacenes: la empresa no tiene contratado el módulo Almacenes')
        segunda = sum((Decimal(s['segunda']) for s in p['segunda']), Decimal('0.000')) if d.item_id else Decimal('0.000')
        if segunda and d.segunda_item_id is None:
            raise ErrorNegocio(422, 'DATOS', f"la partida tiene {segunda} kg de tela de segunda: indique su ítem y su valor de realización por kilo")
        if d.segunda_item_id and not segunda:
            raise ErrorNegocio(422, 'DATOS', 'la partida no tiene tela de segunda')
        if d.segunda_item_id and _existe(repo.hilo(conn, d.segunda_item_id), 'ítem de segunda')['tipo'] != 'tela':
            raise ErrorNegocio(422, 'DATOS', 'el ítem de segunda no es una tela')
        x = repo.partida_interna(conn, partida_id)
        doc = repo.documento_liquidacion(conn, d.fecha.isoformat(), x['cliente_id'])
        _, r = eventos.publicar(conn, 'textil.liquidacion', doc, {'cierre': {'objeto_id': x['objeto_costo_id']}, 'glosa': f"Liquidación de la partida {p['registro']}"},
                                d.fecha.isoformat(), solo=('costos',))
        costo = {c: Decimal(str(v)) for c, v in r['costos']['costo'].items()}
        componentes = {c: costo.get(c, Decimal('0.00')) for c in ('material', 'mano_obra', 'servicio', 'cif_variable', 'cif_fijo')}
        costo_segunda = (segunda * d.valor_kilo_segunda).quantize(Decimal('0.01')) if segunda else Decimal('0.00')
        if d.item_id:
            total = sum(componentes.values(), Decimal('0.00'))
            if costo_segunda >= total:
                raise ErrorNegocio(422, 'DATOS', f"la tela de segunda ({costo_segunda}) vale más que el costo de la partida ({total})")
            kardex = [{'linea': 1, 'tipo': 'ingreso', 'item_id': d.item_id, 'almacen': d.almacen, 'cantidad': str(k['acabado'] - segunda), 'costo': str(total - costo_segunda)}]
            if segunda:
                kardex.append({'linea': 2, 'tipo': 'ingreso', 'item_id': d.segunda_item_id, 'almacen': d.almacen, 'cantidad': str(segunda), 'costo': str(costo_segunda)})
            eventos.publicar(conn, 'textil.ingreso_tela', doc, {'kardex': kardex, 'glosa': f"Tela acabada de la partida {p['registro']}"}, d.fecha.isoformat(),
                             solo=('almacenes', 'contabilidad'))
        repo.registrar_liquidacion(conn, {'partida_id': partida_id, 'documento_id': doc, 'fecha': d.fecha.isoformat(), **k, 'metros': d.metros, 'item_id': d.item_id,
                                          'almacen': d.almacen, **componentes, 'observacion': d.observacion,
                                          'segunda': segunda, 'segunda_item_id': d.segunda_item_id if segunda else None,
                                          'valor_kilo_segunda': d.valor_kilo_segunda if segunda else None, 'costo_segunda': costo_segunda})
        return _resumen(repo.liquidacion(conn, partida_id))


@router.get('/partidas/{partida_id}/talleres')
def control_talleres(partida_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    """X.6: por taller tercero, kilos que cobra (los que recibió) y su valor al precio pactado contra lo que facturó en Compras."""
    with transaccion(token) as conn:
        _abrir(conn, date.today().isoformat(), permiso=False)
        _existe(repo.partida(conn, partida_id), 'partida')
        salida = []
        for t in repo.control_talleres(conn, partida_id):
            alertas = []
            if t['kilos_facturados'] > t['kilos_cobrables']:
                alertas.append(f"facturó {t['kilos_facturados'] - t['kilos_cobrables']} kg más de los que recibió")
            if t['pactado'] is not None and t['facturado'] > t['pactado']:
                alertas.append(f"facturó S/ {t['facturado'] - t['pactado']} más que el precio pactado")
            salida.append({**t, 'por_facturar': max(t['kilos_cobrables'] - t['kilos_facturados'], Decimal('0.000')), 'alertas': alertas})
        return salida


# ---- P-87 (D-158): la mayor merma se reclama al taller y se acuerda un descuento ----
class ReclamoMerma(Estricto):
    fecha: date
    etapa: Literal['tejido', 'tenido', 'lavado']
    ruc_taller: str = Field(pattern=RUC)


@router.post('/partidas/{partida_id}/reclamos-merma', status_code=201)
def reclamar_merma(d: ReclamoMerma, partida_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    """Con el proceso cerrado en el taller tercero y una merma sobre la tolerancia, se le reclama el exceso en kilos."""
    with transaccion(token) as conn:
        _abrir(conn, d.fecha.isoformat())
        p = _existe(repo.partida(conn, partida_id), 'partida')
        if p['estado'] not in ('abierta', 'en_proceso'):
            raise ErrorNegocio(409, 'ESTADO', f"la partida {p['registro']} está {ESTADO_TXT[p['estado']]}")
        g = next((x for x in p[d.etapa] if x['ruc_taller'] == d.ruc_taller), None)
        if g is None:
            raise ErrorNegocio(422, 'DATOS', f"la partida {p['registro']} no se envió a {VERBO[d.etapa]} al taller {d.ruc_taller}")
        if not g['cerrado']:
            raise ErrorNegocio(409, 'ESTADO', f"el {ETAPA[d.etapa]} en el taller {d.ruc_taller} no está cerrado: la merma aún no es final")
        if not g['exceso']:
            raise ErrorNegocio(409, 'SIN_EXCESO', f"la merma de {ETAPA[d.etapa]} en el taller {d.ruc_taller} está dentro de la tolerancia")
        if repo.reclamo_merma_existe(conn, partida_id, d.etapa, d.ruc_taller):
            raise ErrorNegocio(409, 'DUPLICADO', f"la merma de {ETAPA[d.etapa]} del taller {d.ruc_taller} ya se reclamó")
        repo.reclamar_merma(conn, partida_id, d.etapa, d.ruc_taller, g['exceso'], d.fecha.isoformat())
        return repo.partida(conn, partida_id)


@router.put('/reclamos-merma/{reclamo_id}')
def acordar_descuento(d: Reclamo, reclamo_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    """El taller acepta el reclamo: descuento acordado y número de su nota de crédito (D-158: por ahora basta el número)."""
    with transaccion(token) as conn:
        _abrir(conn, date.today().isoformat())
        r = _existe(repo.reclamo_merma(conn, reclamo_id), 'reclamo de merma')
        if r['nota_credito']:
            raise ErrorNegocio(409, 'ESTADO', f"el reclamo ya se atendió con la nota de crédito {r['nota_credito']}")
        repo.atender_reclamo_merma(conn, reclamo_id, d.nota_credito, d.descuento)
        return repo.partida(conn, r['partida_id'])


# ---- Tablero textil (D-159) ----
@router.get('/tablero')
def tablero(desde: date = Query(), hasta: date = Query(), token: str = Depends(token_actual)):
    """Partidas en proceso (dónde están y qué les falta), liquidadas en el rango (rendimiento, mermas y costo por kilo) y talleres (merma por proceso)."""
    if hasta < desde or (hasta - desde).days > 366:
        raise ErrorNegocio(422, 'DATOS', 'el rango va de desde a hasta y no pasa de un año')
    with transaccion(token) as conn:
        _abrir(conn, date.today().isoformat(), permiso=False)
        en_proceso = repo.tablero_en_proceso(conn)
        liquidadas = repo.tablero_liquidadas(conn, desde.isoformat(), hasta.isoformat())
        hilo = sum((x['hilo'] for x in liquidadas), Decimal('0.000'))
        acabado = sum((x['acabado'] for x in liquidadas), Decimal('0.000'))
        costo = sum((x['costo'] for x in liquidadas), Decimal('0.00'))
        return {'resumen': {'en_proceso': len(en_proceso), 'en_talleres': sum((x['en_talleres'] for x in en_proceso), Decimal('0.000')),
                            'liquidadas': len(liquidadas), 'hilo': hilo, 'acabado': acabado,
                            'rendimiento_pct': (acabado * 100 / hilo).quantize(Decimal('0.01')) if hilo else None,
                            'merma_invisible': sum((x['merma_invisible'] for x in liquidadas), Decimal('0.000')),
                            'costo_kilo': (costo / acabado).quantize(Decimal('0.0001')) if acabado else None},
                'en_proceso': en_proceso, 'liquidadas': liquidadas, 'talleres': repo.tablero_talleres(conn, desde.isoformat(), hasta.isoformat())}


# ---- D-183: visto bueno de calidad antes del despacho y configuración ----
class Configuracion(Estricto):
    visto_bueno_despacho: bool


class VistoBueno(Estricto):
    fecha: date
    etapa: Literal['tejido', 'tenido']
    destino: Literal['planta', 'tercero']
    ruc_taller: str | None = Field(default=None, pattern=RUC)
    observacion: str | None = Field(default=None, min_length=2, max_length=200)

    @model_validator(mode='after')
    def coherente(self):
        if (self.destino == 'tercero') != (self.ruc_taller is not None):
            raise ValueError('en tercero va con el RUC del taller; en planta, sin él')
        return self


@router.get('/configuracion')
def ver_configuracion(token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        _abrir(conn, date.today().isoformat(), permiso=False)
        return repo.configuracion(conn)


@router.put('/configuracion')
def cambiar_configuracion(d: Configuracion, token: str = Depends(token_actual)):
    """Si la empresa exige el visto bueno de calidad para recibir el tejido y el teñido de un taller tercero."""
    with transaccion(token) as conn:
        _abrir(conn, date.today().isoformat())
        repo.cambiar_configuracion(conn, d.visto_bueno_despacho)
        return repo.configuracion(conn)


@router.post('/partidas/{partida_id}/vistos-buenos', status_code=201)
def dar_visto_bueno(d: VistoBueno, partida_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    """El auditor de calidad da el visto bueno al tejido o teñido de la partida en el taller para que despache; vale para lo enviado hasta ese momento."""
    with transaccion(token) as conn:
        _abrir(conn, d.fecha.isoformat(), permiso=False)
        repo.exigir_auditor(conn)
        p = _existe(repo.partida(conn, partida_id), 'partida')
        if p['estado'] not in ('abierta', 'en_proceso'):
            raise ErrorNegocio(409, 'ESTADO', f"la partida {p['registro']} está {p['estado']}")
        if d.fecha < date.fromisoformat(p['fecha']):
            raise ErrorNegocio(422, 'DATOS', 'el visto bueno no puede ser anterior a la partida')
        taller = _tercero(conn, d.ruc_taller, 'taller')['id'] if d.ruc_taller else None
        a_quien = f'al taller {d.ruc_taller}' if taller else 'a la planta'
        if taller not in repo.talleres_enviados(conn, partida_id, d.etapa):
            raise ErrorNegocio(422, 'DATOS', f"la partida {p['registro']} no se envió a {VERBO[d.etapa]} {a_quien}")
        if repo.recepcion_etapa(conn, partida_id, d.etapa, taller)['cerrado']:
            raise ErrorNegocio(409, 'ESTADO', f"el {ETAPA[d.etapa]} de la partida {p['registro']} {a_quien.replace('al ', 'en el ').replace('a la ', 'en la ')} ya está cerrado")
        repo.dar_visto_bueno(conn, partida_id, {'etapa': d.etapa, 'destino': d.destino, 'tercero_id': taller, 'fecha': d.fecha.isoformat(), 'observacion': d.observacion})
        return repo.partida(conn, partida_id)
