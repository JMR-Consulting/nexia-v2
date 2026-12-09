"""NEXIA Agroexportación, bloques A.1 y A.2 (D-178): maestros del campo y del producto, ticket de recepción en balanza y calidad de recepción.

La fruta o el producto agrícola (páprika, ajo, pasas...) entra a planta de dos orígenes: acopio a productores, con su guía de remisión, o cosecha
propia de un lote de campo en un fundo propio o alquilado, con su campaña. El ticket de balanza (TBR) es el lote de recepción: su número
es el código de trazabilidad. La calidad de recepción reparte los kilos netos por calibre y categoría, que es la base para pagar al
productor (A.3: por kilo neto recibido, por calibre y categoría)."""
from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Path, Query
from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.comun.errores import ErrorNegocio
from app.comun.sesion import token_actual
from app.db import transaccion
from app.plataforma import eventos
from app.agro import repositorio as repo
from app.agro import repositorio_campo as repo_campo

router = APIRouter(prefix='/api/agro', tags=['agro'])
UUID_RE = r'^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$'
DOCUMENTO = r'^([0-9]{8}|(10|15|17|20)[0-9]{9})$'                         # DNI del productor o RUC
CODIGO = r'^[A-Za-z0-9-]{1,12}$'
KILOS = dict(gt=0, max_digits=12, decimal_places=3)
PORCENTAJE = dict(gt=0, le=100, max_digits=5, decimal_places=2)
TENENCIA = {'propio': 'propio', 'alquilado': 'alquilado', 'productor': 'del productor'}


class Estricto(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)


class Fundo(Estricto):
    codigo: str = Field(pattern=CODIGO)
    nombre: str = Field(min_length=2, max_length=80)
    tenencia: Literal['propio', 'alquilado', 'productor']
    tercero_documento: str | None = Field(default=None, pattern=DOCUMENTO)   # el arrendador o el productor
    ubicacion: str | None = Field(default=None, min_length=2, max_length=120)
    hectareas: Decimal | None = Field(default=None, gt=0, max_digits=10, decimal_places=2)

    @model_validator(mode='after')
    def coherente(self):
        self.codigo = self.codigo.upper()
        if (self.tenencia == 'propio') != (self.tercero_documento is None):
            raise ValueError('el fundo alquilado lleva el documento del arrendador y el del productor, el del productor; el propio, ninguno')
        return self


class LoteCampo(Estricto):
    codigo: str = Field(pattern=CODIGO)
    item_id: str = Field(pattern=UUID_RE)
    variedad: str | None = Field(default=None, min_length=1, max_length=40)
    hectareas: Decimal = Field(gt=0, max_digits=10, decimal_places=2)
    cultivo: Literal['anual', 'permanente'] = 'anual'                     # D-190: la campaña acumula en la 231101 o en la 352201

    @model_validator(mode='after')
    def mayusculas(self):
        self.codigo = self.codigo.upper()
        return self


class Campana(Estricto):
    codigo: str = Field(pattern=r'^[0-9]{4}(-[A-Za-z0-9]{1,4})?$')
    siembra: date
    cosecha_desde: date | None = None

    @model_validator(mode='after')
    def fechas(self):
        self.codigo = self.codigo.upper()
        if self.cosecha_desde and self.cosecha_desde < self.siembra:
            raise ValueError('la cosecha no empieza antes de la siembra')
        return self


class Clase(Estricto):
    codigo: str = Field(pattern=r'^[A-Za-z0-9+-]{1,10}$')
    nombre: str = Field(min_length=1, max_length=40)


class Parametro(Estricto):
    codigo: str = Field(pattern=r'^[A-Za-z0-9_]{1,12}$')
    nombre: str = Field(min_length=2, max_length=40)
    unidad: str = Field(min_length=1, max_length=12)
    minimo: Decimal | None = Field(default=None, max_digits=12, decimal_places=3)
    maximo: Decimal | None = Field(default=None, max_digits=12, decimal_places=3)


class Ficha(Estricto):
    calibres: list[Clase] = Field(min_length=1, max_length=30)
    categorias: list[Clase] = Field(min_length=1, max_length=10)
    parametros: list[Parametro] = Field(default_factory=list, max_length=30)

    @model_validator(mode='after')
    def coherente(self):
        for x in self.calibres + self.categorias + self.parametros:
            x.codigo = x.codigo.upper()
        for nombre, lista in (('calibre', self.calibres), ('categoría', self.categorias), ('parámetro', self.parametros)):
            if len({x.codigo for x in lista}) < len(lista):
                raise ValueError(f'cada código de {nombre} va una sola vez')
        for p in self.parametros:
            if p.minimo is not None and p.maximo is not None and p.minimo > p.maximo:
                raise ValueError(f'en el parámetro {p.codigo} el mínimo pasa al máximo')
        return self


class Defecto(Estricto):
    codigo: str = Field(pattern=r'^[A-Za-z0-9]{1,10}$')
    nombre: str = Field(min_length=2, max_length=60)


class TablaDefectos(Estricto):
    defectos: list[Defecto] = Field(max_length=100)

    @model_validator(mode='after')
    def sin_repetir(self):
        for d in self.defectos:
            d.codigo = d.codigo.upper()
        if len({d.codigo for d in self.defectos}) < len(self.defectos):
            raise ValueError('cada código de defecto va una sola vez')
        return self


class Recepcion(Estricto):
    fecha: date
    origen: Literal['acopio', 'propio']
    productor_documento: str | None = Field(default=None, pattern=DOCUMENTO)
    fundo_id: str | None = Field(default=None, pattern=UUID_RE)            # el fundo del productor, si se conoce
    campana_id: str | None = Field(default=None, pattern=UUID_RE)          # la campaña del lote propio o alquilado
    item_id: str = Field(pattern=UUID_RE)
    variedad: str | None = Field(default=None, min_length=1, max_length=40)
    guia: str | None = Field(default=None, pattern=r'^[A-Za-z0-9]{1,4}-[0-9]{1,8}$')
    placa: str | None = Field(default=None, pattern=r'^[A-Za-z0-9-]{6,8}$')
    envase: str = Field(min_length=2, max_length=20)
    envases: int = Field(ge=1, le=100000)
    peso_bruto: Decimal = Field(**KILOS)
    tara: Decimal = Field(default=Decimal('0'), ge=0, max_digits=12, decimal_places=3)

    @model_validator(mode='after')
    def coherente(self):
        self.guia = self.guia.upper() if self.guia else None
        self.placa = self.placa.upper().replace('-', '') if self.placa else None
        if self.placa is not None and not 6 <= len(self.placa) <= 7:
            raise ValueError('la placa tiene 6 o 7 caracteres')
        if self.tara >= self.peso_bruto:
            raise ValueError('la tara no puede ser igual o mayor que el peso bruto')
        if self.origen == 'acopio' and (self.productor_documento is None or self.guia is None or self.campana_id is not None):
            raise ValueError('el acopio lleva el documento del productor y su guía de remisión, sin campaña')
        if self.origen == 'propio' and (self.campana_id is None or self.productor_documento is not None or self.fundo_id is not None):
            raise ValueError('la cosecha propia lleva la campaña del lote, sin productor ni fundo aparte')
        return self


class ValorParametro(Estricto):
    codigo: str = Field(pattern=r'^[A-Za-z0-9_]{1,12}$')
    valor: Decimal = Field(max_digits=12, decimal_places=3)


class DefectoMuestra(Estricto):
    codigo: str = Field(pattern=r'^[A-Za-z0-9]{1,10}$')
    porcentaje: Decimal = Field(**PORCENTAJE)


class ClaseMuestra(Estricto):
    calibre: str = Field(pattern=r'^[A-Za-z0-9+-]{1,10}$')
    categoria: str = Field(pattern=r'^[A-Za-z0-9+-]{1,10}$')
    porcentaje: Decimal = Field(**PORCENTAJE)


class Calidad(Estricto):
    fecha: date
    muestra: Decimal = Field(gt=0, max_digits=10, decimal_places=3)
    dictamen: Literal['aceptado', 'aceptado_descuento', 'rechazado']
    descuento: Decimal | None = Field(default=None, gt=0, lt=100, max_digits=5, decimal_places=2)
    observacion: str | None = Field(default=None, min_length=2, max_length=200)
    parametros: list[ValorParametro] = Field(default_factory=list, max_length=30)
    defectos: list[DefectoMuestra] = Field(default_factory=list, max_length=50)
    clases: list[ClaseMuestra] = Field(default_factory=list, max_length=300)

    @model_validator(mode='after')
    def coherente(self):
        for x in self.parametros + self.defectos:
            x.codigo = x.codigo.upper()
        for x in self.clases:
            x.calibre, x.categoria = x.calibre.upper(), x.categoria.upper()
        if (self.dictamen == 'aceptado_descuento') != (self.descuento is not None):
            raise ValueError('el descuento va solo, y siempre, con el dictamen aceptado con descuento')
        if self.dictamen == 'rechazado' and self.observacion is None:
            raise ValueError('el rechazo lleva su observación')
        if len({x.codigo for x in self.parametros}) < len(self.parametros) or len({x.codigo for x in self.defectos}) < len(self.defectos):
            raise ValueError('cada parámetro y cada defecto va una sola vez')
        if len({(x.calibre, x.categoria) for x in self.clases}) < len(self.clases):
            raise ValueError('cada calibre con su categoría va una sola vez')
        if self.dictamen != 'rechazado' and sum((x.porcentaje for x in self.clases), Decimal('0')) != 100:
            raise ValueError('el lote aceptado se reparte por calibre y categoría hasta sumar 100 %')
        return self


class Precio(Estricto):
    calibre: str = Field(pattern=r'^[A-Za-z0-9+-]{1,10}$')
    categoria: str = Field(pattern=r'^[A-Za-z0-9+-]{1,10}$')
    precio: Decimal = Field(gt=0, max_digits=12, decimal_places=4)


class ListaPrecios(Estricto):
    desde: date
    precios: list[Precio] = Field(min_length=1, max_length=300)

    @model_validator(mode='after')
    def sin_repetir(self):
        for x in self.precios:
            x.calibre, x.categoria = x.calibre.upper(), x.categoria.upper()
        if len({(x.calibre, x.categoria) for x in self.precios}) < len(self.precios):
            raise ValueError('cada calibre con su categoría va una sola vez')
        return self


class Liquidacion(Estricto):
    fecha: date
    productor_documento: str = Field(pattern=DOCUMENTO)
    comprobante: Literal['01', '04']                                         # factura del acopiador o productor; liquidación de compra
    serie: str = Field(pattern=r'^[A-Za-z0-9]{4}$')
    numero: str = Field(pattern=r'^[0-9]{1,8}$')
    afectacion: Literal['gravado', 'exonerado']
    detraccion_codigo: str | None = Field(default=None, pattern=r'^[0-9]{3}$')
    almacen: str | None = Field(default=None, min_length=1, max_length=20)
    recepciones: list[Annotated[str, Field(pattern=UUID_RE)]] = Field(min_length=1, max_length=100)

    @model_validator(mode='after')
    def coherente(self):
        self.serie, self.numero = self.serie.upper(), self.numero.lstrip('0') or '0'
        if len({x.lower() for x in self.recepciones}) < len(self.recepciones):
            raise ValueError('cada recepción va una sola vez')
        if self.comprobante == '01' and len(self.productor_documento) != 11:
            raise ValueError('la factura la emite un acopiador o productor con RUC')
        return self


def _abrir(conn, fecha: str, permiso: str | None) -> None:
    if not eventos.habilitado(conn, 'agro', fecha):
        raise ErrorNegocio(403, 'MODULO', 'la empresa no tiene contratado el módulo Agroexportación')
    if permiso:
        repo.exigir_permiso(conn, permiso)


def _existe(x: dict | None, que: str) -> dict:
    if x is None:
        raise ErrorNegocio(404, 'NO_EXISTE', f'{que} inexistente')
    return x


def _tercero(conn, numero: str, rol: str) -> dict:
    t = repo.tercero(conn, numero)
    if t is None:
        raise ErrorNegocio(422, 'DATOS', f'el {rol} con documento {numero} no está registrado en Terceros')
    return t


def _producto(conn, item_id: str) -> dict:
    p = _existe(repo.producto(conn, item_id), 'producto')
    if p['tipo'] != 'agricola':
        raise ErrorNegocio(422, 'DATOS', f"el ítem {p['codigo']} no es un producto agrícola")
    return p


# ---- A.1: fundos, lotes de campo y campañas ----
@router.post('/fundos', status_code=201)
def crear_fundo(d: Fundo, token: str = Depends(token_actual)):
    """Fundo propio, alquilado (con el documento del arrendador) o del productor que acopia."""
    with transaccion(token) as conn:
        _abrir(conn, date.today().isoformat(), 'agro.maestro.administrar')
        rol = {'alquilado': 'arrendador', 'productor': 'productor'}.get(d.tenencia)
        t = _tercero(conn, d.tercero_documento, rol) if rol else None
        if repo.fundo_repetido(conn, d.codigo):
            raise ErrorNegocio(409, 'DUPLICADO', f'ya existe el fundo {d.codigo}')
        datos = d.model_dump(exclude={'tercero_documento'})
        datos['tercero_id'] = t['id'] if t else None
        return repo.fundo(conn, repo.crear_fundo(conn, datos))


@router.get('/fundos')
def listar_fundos(token: str = Depends(token_actual)):
    """Fundos con sus lotes de campo y las campañas de cada lote."""
    with transaccion(token) as conn:
        _abrir(conn, date.today().isoformat(), None)
        return repo.fundos(conn)


@router.post('/fundos/{fundo_id}/lotes', status_code=201)
def crear_lote(d: LoteCampo, fundo_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    """Lote de campo del fundo: su cultivo (producto agrícola), variedad y hectáreas."""
    with transaccion(token) as conn:
        _abrir(conn, date.today().isoformat(), 'agro.maestro.administrar')
        f = _existe(repo.fundo(conn, fundo_id), 'fundo')
        _producto(conn, d.item_id)
        if repo.lote_repetido(conn, fundo_id, d.codigo):
            raise ErrorNegocio(409, 'DUPLICADO', f"el fundo {f['codigo']} ya tiene el lote {d.codigo}")
        repo.crear_lote(conn, fundo_id, d.model_dump())
        return repo.fundo(conn, fundo_id)


@router.post('/lotes/{lote_id}/campanas', status_code=201)
def crear_campana(d: Campana, lote_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    """Campaña del lote propio o alquilado, desde su siembra. Un lote tiene una sola campaña abierta."""
    with transaccion(token) as conn:
        _abrir(conn, d.siembra.isoformat(), 'agro.maestro.administrar')
        lt = _existe(repo.lote(conn, lote_id), 'lote de campo')
        if lt['tenencia'] == 'productor':
            raise ErrorNegocio(422, 'DATOS', f"el lote {lt['codigo']} es de un fundo del productor: la campaña es de los lotes propios o alquilados")
        previa = repo.campana_existente(conn, lote_id, d.codigo)
        if previa:
            raise ErrorNegocio(409, 'DUPLICADO', f"el lote {lt['codigo']} ya tiene la campaña {previa['codigo']}" + (' abierta' if previa['codigo'] != d.codigo else ''))
        c = repo.crear_campana(conn, lote_id, {**d.model_dump(), 'siembra': d.siembra.isoformat(),
                                               'cosecha_desde': d.cosecha_desde.isoformat() if d.cosecha_desde else None})
        repo_campo.crear_objeto(conn, c)                                     # D-189: la campaña es un objeto de costo
        return repo.fundo(conn, lt['fundo_id'])


# ---- ficha del producto y tabla de defectos ----
@router.get('/productos/{item_id}/ficha')
def ver_ficha(item_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        _abrir(conn, date.today().isoformat(), None)
        p = _producto(conn, item_id)
        return {'item_id': p['id'], 'producto': p['codigo'], 'descripcion': p['descripcion'], **repo.ficha(conn, item_id)}


@router.put('/productos/{item_id}/ficha')
def guardar_ficha(d: Ficha, item_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    """Calibres, categorías (en su orden) y parámetros de calidad con su rango del producto. Reemplaza la ficha; no quita lo ya usado."""
    with transaccion(token) as conn:
        _abrir(conn, date.today().isoformat(), 'agro.maestro.administrar')
        p = _producto(conn, item_id)
        usados = repo.ficha_en_uso(conn, item_id, [x.codigo for x in d.calibres], [x.codigo for x in d.categorias], [x.codigo for x in d.parametros])
        if usados:
            raise ErrorNegocio(409, 'EN_USO', f"no se puede quitar {', '.join(usados)}: ya se usó en la calidad de una recepción")
        clases = [{'tipo': t, 'codigo': x.codigo, 'nombre': x.nombre, 'orden': n} for t, lista in (('calibre', d.calibres), ('categoria', d.categorias))
                  for n, x in enumerate(lista, 1)]
        repo.reemplazar_ficha(conn, item_id, clases, [x.model_dump() for x in d.parametros])
        return {'item_id': p['id'], 'producto': p['codigo'], 'descripcion': p['descripcion'], **repo.ficha(conn, item_id)}


# ---- D-200: ítem de la fruta propia del producto ----
class FrutaPropia(Estricto):
    item_propio_id: str = Field(pattern=UUID_RE)


def _fruta_propia(conn, p: dict) -> dict:
    x = repo.item_propio(conn, p['id'])
    return {'item_id': p['id'], 'producto': p['codigo'], 'item_propio_id': x['item_id'] if x else None, 'item_propio': x['codigo'] if x else None,
            'descripcion_propio': x['descripcion'] if x else None}


@router.get('/productos/{item_id}/fruta-propia')
def ver_fruta_propia(item_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        _abrir(conn, date.today().isoformat(), None)
        return _fruta_propia(conn, _producto(conn, item_id))


@router.put('/productos/{item_id}/fruta-propia')
def guardar_fruta_propia(d: FrutaPropia, item_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    """Ítem del kárdex con que entra la cosecha propia del producto: su costo (valor razonable, NIC 41) no se promedia con el de la fruta comprada.
    No se cambia una vez que entró una cosecha con él."""
    with transaccion(token) as conn:
        _abrir(conn, date.today().isoformat(), 'agro.maestro.administrar')
        p = _producto(conn, item_id)
        c = _existe(repo.candidato_propio(conn, d.item_propio_id), 'ítem')
        if c['id'] == p['id']:
            raise ErrorNegocio(422, 'DATOS', 'la fruta propia va en un ítem distinto del producto: así no se promedia con la comprada')
        if not c['afecta_almacen']:
            raise ErrorNegocio(422, 'DATOS', f"el ítem {c['codigo']} no está en un rubro que afecte al almacén")
        if c['unidad_base'] != repo.unidad(conn, p['id']):
            raise ErrorNegocio(422, 'DATOS', f"el ítem {c['codigo']} debe tener la misma unidad que {p['codigo']}")
        if c['recibido']:
            raise ErrorNegocio(422, 'DATOS', f"el ítem {c['codigo']} es un producto que se recibe en balanza: no puede ser la fruta propia de otro")
        if c['de_otro'] and c['de_otro'] != p['codigo']:
            raise ErrorNegocio(409, 'EXISTE', f"el ítem {c['codigo']} ya es la fruta propia de {c['de_otro']}")
        actual = repo.item_propio(conn, p['id'])
        if actual and actual['item_id'] != c['id'] and repo.cosechas_con_item(conn, actual['item_id']):
            raise ErrorNegocio(409, 'EN_USO', f"ya entraron cosechas con el ítem {actual['codigo']}: no se cambia")
        repo.guardar_item_propio(conn, p['id'], c['id'])
        return _fruta_propia(conn, p)


@router.get('/defectos')
def ver_defectos(token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        _abrir(conn, date.today().isoformat(), None)
        return repo.defectos(conn)


@router.put('/defectos')
def guardar_defectos(d: TablaDefectos, token: str = Depends(token_actual)):
    """Tabla de defectos de la calidad de recepción (hongo, quemado, partido, impurezas...). No quita los ya usados."""
    with transaccion(token) as conn:
        _abrir(conn, date.today().isoformat(), 'agro.maestro.administrar')
        usados = repo.defectos_en_uso(conn, [x.codigo for x in d.defectos])
        if usados:
            raise ErrorNegocio(409, 'EN_USO', f"no se puede quitar {', '.join(usados)}: ya se registró en la calidad de una recepción")
        repo.reemplazar_defectos(conn, [x.model_dump() for x in d.defectos])
        return repo.defectos(conn)


# ---- A.1: ticket de recepción en balanza ----
@router.post('/recepciones', status_code=201)
def registrar_recepcion(d: Recepcion, token: str = Depends(token_actual)):
    """Ticket de balanza: peso bruto, tara y neto del producto que entra a planta, del productor (acopio, con su guía) o de la cosecha
    del lote propio o alquilado (con su campaña abierta). Su número es el código del lote de recepción."""
    with transaccion(token) as conn:
        _abrir(conn, d.fecha.isoformat(), 'agro.recepcion.registrar')
        p = _producto(conn, d.item_id)
        datos = d.model_dump(exclude={'productor_documento'})
        datos.update(fecha=d.fecha.isoformat(), tercero_id=None)
        if d.origen == 'acopio':
            t = _tercero(conn, d.productor_documento, 'productor')
            if d.fundo_id:
                f = _existe(repo.fundo(conn, d.fundo_id), 'fundo')
                if f['tenencia'] != 'productor' or f['tercero_documento'] != d.productor_documento:
                    raise ErrorNegocio(422, 'DATOS', f"el fundo {f['codigo']} no es del productor {t['nombre']}")
            previo = repo.guia_repetida(conn, t['id'], d.guia)
            if previo:
                raise ErrorNegocio(409, 'DUPLICADO', f'la guía {d.guia} del productor ya se recibió en {previo}')
            datos['tercero_id'] = t['id']
        else:
            c = _existe(repo.campana(conn, d.campana_id), 'campaña')
            if c['estado'] != 'abierta':
                raise ErrorNegocio(409, 'ESTADO', f"la campaña {c['codigo']} del lote {c['lote']} está cerrada")
            if c['item_id'] != p['id']:
                raise ErrorNegocio(422, 'DATOS', f"el lote {c['lote']} del fundo {c['fundo']} no es de {p['codigo']}")
            if d.fecha < c['siembra']:
                raise ErrorNegocio(422, 'DATOS', f"la cosecha no puede ser anterior a la siembra de la campaña {c['codigo']} ({c['siembra'].isoformat()})")
            datos.update(fundo_id=c['fundo_id'], variedad=d.variedad or c['variedad'])
        return repo.recepcion(conn, repo.crear_recepcion(conn, datos))


@router.get('/recepciones')
def listar_recepciones(desde: date, hasta: date, estado: Literal['por_evaluar', 'aceptado', 'aceptado_descuento', 'rechazado', 'anulada'] | None = None,
                       token: str = Depends(token_actual)):
    if hasta < desde or (hasta - desde).days > 366:
        raise ErrorNegocio(422, 'DATOS', 'el periodo va de una fecha a otra igual o posterior, de hasta un año')
    with transaccion(token) as conn:
        _abrir(conn, date.today().isoformat(), None)
        return repo.recepciones(conn, desde.isoformat(), hasta.isoformat(), estado)


@router.get('/recepciones/{recepcion_id}')
def ver_recepcion(recepcion_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    """El lote de recepción con su calidad (null si aún no se evalúa)."""
    with transaccion(token) as conn:
        _abrir(conn, date.today().isoformat(), None)
        r = _existe(repo.recepcion(conn, recepcion_id), 'recepción')
        return {**r, 'calidad': repo.calidad(conn, recepcion_id)}


# ---- A.2: calidad de recepción ----
@router.put('/recepciones/{recepcion_id}/calidad')
def registrar_calidad(d: Calidad, recepcion_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    """Muestra, parámetros del producto (con su rango), defectos en % y reparto de los kilos netos por calibre y categoría; dictamen aceptado,
    aceptado con descuento o rechazado. Se puede corregir mientras el lote no se liquide al productor."""
    with transaccion(token) as conn:
        _abrir(conn, d.fecha.isoformat(), 'agro.calidad.registrar')
        r = _existe(repo.recepcion(conn, recepcion_id), 'recepción')
        if r['estado'] == 'anulada':
            raise ErrorNegocio(409, 'ESTADO', f"la recepción {r['registro']} está anulada")
        if r['liquidacion']:
            raise ErrorNegocio(409, 'ESTADO', f"la recepción {r['registro']} ya se liquidó al productor en {r['liquidacion']}")
        if d.fecha < date.fromisoformat(r['fecha']):
            raise ErrorNegocio(422, 'DATOS', f"la calidad no puede ser anterior a la recepción {r['registro']} ({r['fecha']})")
        if d.muestra > r['neto']:
            raise ErrorNegocio(422, 'DATOS', f"la muestra pasa los {r['neto']} kg netos de {r['registro']}")
        f = repo.ficha(conn, r['item_id'])
        validos = {'calibre': {x['codigo'] for x in f['calibres']}, 'categoria': {x['codigo'] for x in f['categorias']},
                   'parametro': {x['codigo'] for x in f['parametros']}, 'defecto': {x['codigo'] for x in repo.defectos(conn)}}
        faltan = ([f'calibre {x.calibre}' for x in d.clases if x.calibre not in validos['calibre']]
                  + [f'categoría {x.categoria}' for x in d.clases if x.categoria not in validos['categoria']]
                  + [f'parámetro {x.codigo}' for x in d.parametros if x.codigo not in validos['parametro']]
                  + [f'defecto {x.codigo}' for x in d.defectos if x.codigo not in validos['defecto']])
        if faltan:
            raise ErrorNegocio(422, 'DATOS', f"no están en la ficha de {r['producto']} ni en la tabla de defectos: {', '.join(sorted(set(faltan)))}")
        repo.guardar_calidad(conn, recepcion_id, {**d.model_dump(include={'muestra', 'dictamen', 'descuento', 'observacion'}), 'fecha': d.fecha.isoformat()},
                             [x.model_dump() for x in d.parametros], [x.model_dump() for x in d.defectos], [x.model_dump() for x in d.clases])
        return {**repo.recepcion(conn, recepcion_id), 'calidad': repo.calidad(conn, recepcion_id)}


# ---- A.3: precios y liquidación al productor ----
C2, C4 = Decimal('0.01'), Decimal('0.0001')


def _r(x: Decimal, q: Decimal = C2) -> Decimal:
    return x.quantize(q, rounding=ROUND_HALF_UP)


@router.get('/productos/{item_id}/precios')
def ver_precios(item_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    """Listas de precios del producto por kilo neto, por calibre y categoría, de la más reciente a la más antigua."""
    with transaccion(token) as conn:
        _abrir(conn, date.today().isoformat(), None)
        _producto(conn, item_id)
        return repo.precios(conn, item_id)


@router.put('/productos/{item_id}/precios')
def guardar_precios(d: ListaPrecios, item_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    """Precio por kilo neto recibido (sin IGV), por calibre y categoría, vigente desde una fecha. Reemplaza la lista de esa misma fecha."""
    with transaccion(token) as conn:
        _abrir(conn, d.desde.isoformat(), 'agro.liquidacion.registrar')
        p = _producto(conn, item_id)
        f = repo.ficha(conn, item_id)
        cal, cat = {x['codigo'] for x in f['calibres']}, {x['codigo'] for x in f['categorias']}
        faltan = sorted({f'calibre {x.calibre}' for x in d.precios if x.calibre not in cal} | {f'categoría {x.categoria}' for x in d.precios if x.categoria not in cat})
        if faltan:
            raise ErrorNegocio(422, 'DATOS', f"no están en la ficha de {p['codigo']}: {', '.join(faltan)}")
        repo.guardar_precios(conn, item_id, d.desde.isoformat(), [x.model_dump() for x in d.precios])
        return repo.precios(conn, item_id)


def _valorizar(conn, d: Liquidacion, tercero: dict) -> tuple[list[dict], list[dict]]:
    """Cada calibre y categoría de cada recepción: kilos de la calidad, precio de la lista a la fecha de la recepción, rebajado por el
    descuento de la calidad. Devuelve las líneas y las recepciones."""
    lineas, recepciones, sin_precio = [], [], []
    for i in d.recepciones:
        r = _existe(repo.recepcion(conn, i), 'recepción')
        if r['origen'] != 'acopio' or r['productor_documento'] != d.productor_documento:
            raise ErrorNegocio(422, 'DATOS', f"la recepción {r['registro']} no es del productor {tercero['nombre']}")
        if r['estado'] == 'anulada':
            raise ErrorNegocio(409, 'ESTADO', f"la recepción {r['registro']} está anulada")
        if r['liquidacion']:
            raise ErrorNegocio(409, 'ESTADO', f"la recepción {r['registro']} ya se liquidó en {r['liquidacion']}")
        if r['estado'] in ('por_evaluar', 'rechazado'):
            raise ErrorNegocio(409, 'ESTADO', f"la recepción {r['registro']} está {'por evaluar' if r['estado'] == 'por_evaluar' else 'rechazada'}: se liquida lo aceptado")
        if date.fromisoformat(r['fecha']) > d.fecha:
            raise ErrorNegocio(422, 'DATOS', f"la liquidación no puede ser anterior a la recepción {r['registro']} ({r['fecha']})")
        q = repo.calidad(conn, i)
        for k in q['clases']:
            precio = repo.precio_vigente(conn, r['item_id'], k['calibre'], k['categoria'], r['fecha'])
            if precio is None:
                sin_precio.append(f"{r['producto']} {k['calibre']}/{k['categoria']}")
                continue
            neto = _r(precio * (1 - (q['descuento'] or Decimal('0')) / 100), C4)
            lineas.append({'recepcion_id': i, 'recepcion': r['registro'], 'item_id': r['item_id'], 'producto': r['producto'], 'calibre': k['calibre'],
                           'categoria': k['categoria'], 'kilos': k['kilos'], 'precio': precio, 'descuento': q['descuento'], 'importe': _r(k['kilos'] * neto)})
        recepciones.append(r)
    if sin_precio:
        raise ErrorNegocio(422, 'DATOS', f"falta el precio a la fecha de la recepción de: {', '.join(sorted(set(sin_precio)))}")
    return lineas, recepciones


@router.post('/liquidaciones/vista-previa')
def previsualizar(d: Liquidacion, token: str = Depends(token_actual)):
    """Calcula la liquidación sin registrarla."""
    return _liquidar(d, token, registrar=False)


@router.post('/liquidaciones', status_code=201)
def liquidar(d: Liquidacion, token: str = Depends(token_actual)):
    """Liquidación al productor de una o más recepciones aceptadas: kilos netos por calibre y categoría al precio de la lista, rebajado por el
    descuento de calidad. Con factura (del acopiador o productor con RUC) o con liquidación de compra, en la que la empresa retiene el IGV y
    lo paga a SUNAT. La detracción, si corresponde, se calcula sobre el total. Pasa a la cartera por pagar, al kárdex y al asiento."""
    return _liquidar(d, token, registrar=True)


def _liquidar(d: Liquidacion, token: str, registrar: bool) -> dict:
    with transaccion(token) as conn:
        _abrir(conn, d.fecha.isoformat(), 'agro.liquidacion.registrar')
        t = _tercero(conn, d.productor_documento, 'productor')
        if registrar and repo.comprobante_repetido(conn, t['id'], d.comprobante, d.serie, d.numero):
            raise ErrorNegocio(409, 'DUPLICADO', f"el comprobante {d.serie}-{d.numero} del productor ya se liquidó")
        lineas, _ = _valorizar(conn, d, t)
        base = sum((x['importe'] for x in lineas), Decimal('0.00'))
        tasa_igv = repo.tasa(conn, 'igv', 'general', d.fecha.isoformat())['tasa']
        igv = _r(base * tasa_igv) if d.afectacion == 'gravado' else Decimal('0.00')
        total = base + igv
        retenido = igv if d.comprobante == '04' else Decimal('0.00')
        detraccion = None
        if d.detraccion_codigo:
            tasa = repo.tasa(conn, 'detraccion', d.detraccion_codigo, d.fecha.isoformat())
            if tasa is None:
                raise ErrorNegocio(422, 'DATOS', f'el código de detracción {d.detraccion_codigo} no existe o no está vigente')
            if tasa['monto_minimo'] is not None and total <= tasa['monto_minimo']:
                raise ErrorNegocio(422, 'DATOS', f"la operación no supera S/ {tasa['monto_minimo']}: no corresponde detracción")
            detraccion = _r(total * tasa['tasa'])
        rubros = {i: repo.rubro(conn, i) for i in sorted({x['item_id'] for x in lineas})}
        con_almacen = eventos.habilitado(conn, 'almacenes', d.fecha.isoformat())
        al_kardex = con_almacen and any(r['afecta_almacen'] for r in rubros.values())
        if d.almacen and not al_kardex:
            raise ErrorNegocio(422, 'DATOS', 'la liquidación no lleva almacén: el producto no ingresa al kárdex o el módulo Almacenes no está activo')
        if al_kardex and not d.almacen:
            raise ErrorNegocio(422, 'DATOS', 'indique el almacén: el producto ingresa al kárdex')
        resumen = {'productor_documento': d.productor_documento, 'productor': t['nombre'], 'comprobante': d.comprobante, 'numero': f'{d.serie}-{d.numero}',
                   'afectacion': d.afectacion, 'base': base, 'igv': igv, 'total': total, 'igv_retenido': retenido, 'a_pagar': total - retenido,
                   'detraccion_codigo': d.detraccion_codigo, 'detraccion': detraccion, 'almacen': d.almacen,
                   'lineas': [{k: x[k] for k in ('recepcion', 'producto', 'calibre', 'categoria', 'kilos', 'precio', 'descuento', 'importe')} for x in lineas]}
        if not registrar:
            return resumen
        doc = repo.crear_liquidacion(conn, {'fecha': d.fecha.isoformat(), 'tercero_id': t['id'], 'comprobante': d.comprobante, 'serie': d.serie, 'numero': d.numero,
                                            'afectacion': d.afectacion, 'base': base, 'igv': igv, 'total': total, 'igv_retenido': retenido,
                                            'detraccion_codigo': d.detraccion_codigo, 'detraccion': detraccion, 'almacen': d.almacen if al_kardex else None}, lineas)
        s = lambda v: format(v, 'f')
        por_item = {}
        for x in lineas:
            a = por_item.setdefault(x['item_id'], {'kilos': Decimal('0'), 'base': Decimal('0.00')})
            a['kilos'] += x['kilos']
            a['base'] += x['importe']
        datos = {'lineas': [{'rubro_id': rubros[i]['rubro_id'], 'base': s(a['base']), **({'base_bien': s(a['base'])} if rubros[i]['afecta_almacen'] and al_kardex else {})}
                            for i, a in por_item.items()],
                 'igv': s(igv), 'total': s(total), 'igv_retenido': s(retenido), 'neto': s(total - retenido),
                 'glosa': f"{'Factura' if d.comprobante == '01' else 'Liquidación de compra'} {d.serie}-{d.numero} · {t['nombre']}"[:200],
                 'cartera': {'lado': 'pagar', 'tercero_id': t['id'], 'comprobante': f'{d.serie}-{d.numero}', 'fecha': d.fecha.isoformat(), 'vencimiento': None,
                             'moneda': 'PEN', 'total': s(total - retenido), 'signo': 1, 'detraccion': s(detraccion) if detraccion else None}}
        if al_kardex:
            datos['kardex'] = [{'linea': n, 'tipo': 'ingreso', 'item_id': i, 'almacen': d.almacen, 'cantidad': s(a['kilos']), 'costo': s(a['base'])}
                               for n, (i, a) in enumerate(por_item.items(), 1) if rubros[i]['afecta_almacen']]
        _, r = eventos.publicar(conn, 'agro.liquidacion' if d.comprobante == '01' else 'agro.liquidacion_compra', doc, datos, d.fecha.isoformat())
        if 'contabilidad' in r and r['contabilidad']['asiento_id'] is None:
            raise ErrorNegocio(409, 'SIN_ASIENTO', 'la liquidación no genera asiento con la plantilla vigente')
        return {**repo.liquidacion(conn, doc), 'asiento_id': r.get('contabilidad', {}).get('asiento_id')}


@router.get('/liquidaciones')
def listar_liquidaciones(desde: date, hasta: date, token: str = Depends(token_actual)):
    if hasta < desde or (hasta - desde).days > 366:
        raise ErrorNegocio(422, 'DATOS', 'el periodo va de una fecha a otra igual o posterior, de hasta un año')
    with transaccion(token) as conn:
        _abrir(conn, date.today().isoformat(), None)
        return repo.liquidaciones(conn, desde.isoformat(), hasta.isoformat())


@router.get('/liquidaciones/{liquidacion_id}')
def ver_liquidacion(liquidacion_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        _abrir(conn, date.today().isoformat(), None)
        return _existe(repo.liquidacion(conn, liquidacion_id), 'liquidación')
