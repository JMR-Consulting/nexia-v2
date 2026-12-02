"""NEXIA Manufactura M.3: la orden de corte (D-162).

La orden de corte nace de la OP con su número de tizado (001, 002…). Por cada componente (cuerpo, manga, cuello…) lleva la tela, la partida de
donde viene y los kilos programados. El almacén atiende la tela con un vale que la descarga del kárdex y la carga a la OP como material; el
asiento lo genera Contabilidad con la plantilla manufactura.atencion_tela. En el corte se registran los tendidos (kilos, paños, largo, ancho y
piezas por paño) y las mermas por tipo: retazos, puntas, entrecortes, tela fallada y la devolución de primera y de segunda. Lo atendido que no
queda explicado por tendidos y mermas es la merma invisible del corte."""
from datetime import date
from decimal import Decimal
from typing import Literal

from fastapi import APIRouter, Depends, Path, Query
from pydantic import Field, model_validator

from app.comun.errores import ErrorNegocio
from app.comun.sesion import token_actual
from app.db import transaccion
from app.manufactura import repositorio_corte as repo
from app.manufactura.router import UUID_RE, Estricto, _abrir, _op
from app.plataforma import eventos

router = APIRouter(prefix='/api/manufactura', tags=['manufactura'])
KILOS = dict(gt=0, max_digits=12, decimal_places=3)


class TelaCorte(Estricto):
    componente: str = Field(pattern=r'^[A-Za-z0-9 ]{2,20}$')
    item_id: str = Field(pattern=UUID_RE)
    partida: str | None = Field(default=None, pattern=r'^[A-Za-z0-9-]{1,20}$')
    programado: Decimal = Field(**KILOS)

    @model_validator(mode='after')
    def mayusculas(self):
        self.componente = self.componente.upper()
        self.partida = self.partida.upper() if self.partida else None
        return self


class NuevoCorte(Estricto):
    fecha: date
    prendas: int | None = Field(default=None, gt=0, le=10_000_000)
    observacion: str | None = Field(default=None, min_length=2, max_length=200)
    telas: list[TelaCorte] = Field(min_length=1, max_length=20)

    @model_validator(mode='after')
    def sin_repetir(self):
        if len({t.componente for t in self.telas}) < len(self.telas):
            raise ValueError('cada componente va una sola vez en la orden de corte')
        return self


class Atencion(Estricto):
    fecha: date
    linea: int = Field(ge=1, le=20)
    almacen: str = Field(pattern=r'^[A-Za-z0-9_-]{1,20}$')
    kilos: Decimal = Field(**KILOS)
    bultos: int | None = Field(default=None, gt=0, le=10_000)


class Tendido(Estricto):
    fecha: date
    linea: int = Field(ge=1, le=20)
    kilos: Decimal = Field(**KILOS)
    panos: int = Field(ge=1, le=2000)
    largo: Decimal = Field(gt=0, max_digits=6, decimal_places=2)
    ancho: Decimal = Field(gt=0, max_digits=4, decimal_places=2)
    piezas_pano: int = Field(ge=1, le=500)


class Merma(Estricto):
    """D-164 (P-89): la devolución de primera vuelve al almacén; los retazos y las puntas son desperdicio vendible que entra a la 22 con el
    ítem de desperdicio y su valor por kilo. Lo demás (entrecorte, tela fallada, devolución de segunda) queda sin valor en el costo de la OP."""
    fecha: date
    linea: int = Field(ge=1, le=20)
    tipo: Literal['retazo', 'punta', 'entrecorte', 'fallada', 'devolucion_primera', 'devolucion_segunda']
    kilos: Decimal = Field(**KILOS)
    almacen: str | None = Field(default=None, pattern=r'^[A-Za-z0-9_-]{1,20}$')
    item_id: str | None = Field(default=None, pattern=UUID_RE)
    valor_kilo: Decimal | None = Field(default=None, gt=0, max_digits=10, decimal_places=4)

    @model_validator(mode='after')
    def segun_tipo(self):
        if self.tipo in ('retazo', 'punta'):
            if not (self.almacen and self.item_id and self.valor_kilo):
                raise ValueError('el retazo y la punta son desperdicio vendible: van con almacén, ítem de desperdicio y valor por kilo')
        elif self.tipo == 'devolucion_primera':
            if not self.almacen or self.item_id or self.valor_kilo:
                raise ValueError('la devolución de primera va con el almacén que la recibe; el ítem y su costo son los de la tela atendida')
        elif self.almacen or self.item_id or self.valor_kilo:
            raise ValueError(f'{self.tipo.replace("_", " ")} no tiene valor: queda en el costo de la OP')
        self.almacen = self.almacen.upper() if self.almacen else None
        return self


class Cierre(Estricto):
    fecha: date


def _corte(conn, corte_id: str) -> dict:
    x = repo.corte(conn, corte_id)
    if x is None:
        raise ErrorNegocio(404, 'NO_EXISTE', 'orden de corte inexistente')
    return x


def _abierta(x: dict, fecha: date) -> None:
    if x['estado'] != 'abierta':
        raise ErrorNegocio(409, 'ESTADO', f"la orden de corte {x['registro']} está cerrada")
    if fecha < date.fromisoformat(x['fecha']):
        raise ErrorNegocio(422, 'DATOS', f"la fecha no puede ser anterior a la orden de corte {x['registro']}")


def _linea(x: dict, linea: int) -> dict:
    t = next((t for t in x['telas'] if t['linea'] == linea), None)
    if t is None:
        raise ErrorNegocio(422, 'DATOS', f"la orden de corte {x['registro']} no tiene la línea {linea}")
    return t


@router.post('/ops/{op_id}/cortes', status_code=201)
def crear(d: NuevoCorte, op_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    """Orden de corte de la OP: el tizado es correlativo dentro de la OP. Cada componente lleva una tela."""
    with transaccion(token) as conn:
        _abrir(conn, d.fecha.isoformat(), submodulo='corte')
        o = _op(conn, op_id)
        if o['estado'] not in ('abierta', 'en_proceso'):
            raise ErrorNegocio(409, 'ESTADO', f"la OP {o['registro']} está {o['estado'].replace('_', ' ')}")
        if d.fecha < date.fromisoformat(o['fecha']):
            raise ErrorNegocio(422, 'DATOS', 'la orden de corte no puede ser anterior a la OP')
        ids = [t.item_id for t in d.telas]
        it = repo.telas(conn, ids)
        if faltan := [i for i in ids if i not in it]:
            raise ErrorNegocio(404, 'NO_EXISTE', f"ítem inexistente: {', '.join(faltan)}")
        if otros := [it[i]['codigo'] for i in ids if it[i]['tipo'] != 'tela']:
            raise ErrorNegocio(422, 'DATOS', f"no es una tela: {', '.join(otros)}")
        doc = repo.documento(conn, 'OCO', d.fecha.isoformat())
        repo.crear(conn, doc, {'op_id': op_id, 'tizado': repo.siguiente_tizado(conn, op_id), 'fecha': d.fecha.isoformat(), 'prendas': d.prendas,
                               'observacion': d.observacion}, [t.model_dump() for t in d.telas])
        return repo.corte(conn, doc)


@router.get('/cortes')
def listar(op_id: str | None = Query(default=None, pattern=UUID_RE), estado: Literal['abierta', 'cerrada'] | None = Query(default=None),
           token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        _abrir(conn, date.today().isoformat(), permiso=False, submodulo='corte')
        return repo.cortes(conn, op_id, estado)


@router.get('/cortes/{corte_id}')
def ver(corte_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        _abrir(conn, date.today().isoformat(), permiso=False, submodulo='corte')
        return _corte(conn, corte_id)


@router.post('/cortes/{corte_id}/atenciones', status_code=201)
def atender(d: Atencion, corte_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    """Vale de tela del almacén al corte: el kárdex la descarga al costo promedio y la carga a la OP como material."""
    with transaccion(token) as conn:
        fecha = d.fecha.isoformat()
        _abrir(conn, fecha, submodulo='corte')
        x = _corte(conn, corte_id)
        _abierta(x, d.fecha)
        t = _linea(x, d.linea)
        if not eventos.habilitado(conn, 'almacenes', fecha):
            raise ErrorNegocio(409, 'MODULO', 'la tela se atiende desde el kárdex: la empresa no tiene contratado el módulo Almacenes')
        doc = repo.documento(conn, 'ATL', fecha)
        _, r = eventos.publicar(conn, 'manufactura.atencion_tela', doc, {
            'kardex': [{'linea': 1, 'tipo': 'consumo', 'item_id': t['item_id'], 'almacen': d.almacen.upper(), 'cantidad': str(d.kilos),
                        'objeto_id': repo.objeto_op(conn, x['op_id'])}],
            'glosa': f"Tela {t['tela']} al corte {x['registro']} ({t['componente']}) de la OP {x['op']}"[:200]}, fecha)
        costo = sum((m['costo_total'] for m in r['almacenes']['movimientos']), Decimal('0.00'))
        repo.atender(conn, doc, corte_id, {'linea': d.linea, 'fecha': fecha, 'almacen': d.almacen.upper(), 'kilos': d.kilos, 'bultos': d.bultos, 'costo': costo})
        return repo.corte(conn, corte_id)


def _cabe(x: dict, t: dict, kilos: Decimal, que: str) -> None:
    if kilos > t['sin_explicar']:
        raise ErrorNegocio(422, 'DATOS', f"del {t['componente']} quedan {t['sin_explicar']} kg atendidos sin tender ni mermar y {que} trae {kilos}")


@router.post('/cortes/{corte_id}/tendidos', status_code=201)
def tender(d: Tendido, corte_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    """Tendido de un componente: kilos, paños, largo y ancho del tendido y piezas por paño. No se tiende más tela de la atendida."""
    with transaccion(token) as conn:
        _abrir(conn, d.fecha.isoformat(), submodulo='corte')
        x = _corte(conn, corte_id)
        _abierta(x, d.fecha)
        _cabe(x, _linea(x, d.linea), d.kilos, 'el tendido')
        repo.tender(conn, corte_id, {**d.model_dump(), 'fecha': d.fecha.isoformat()})
        return repo.corte(conn, corte_id)


@router.post('/cortes/{corte_id}/mermas', status_code=201)
def mermar(d: Merma, corte_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    """Merma del corte por tipo. La devolución de primera reingresa la tela al almacén al costo con que salió; el retazo y la punta entran
    a la 22 como desperdicio vendible a su valor por kilo; ambos rebajan la OP. Lo demás queda sin valor en el costo de la OP."""
    with transaccion(token) as conn:
        fecha = d.fecha.isoformat()
        _abrir(conn, fecha, submodulo='corte')
        x = _corte(conn, corte_id)
        _abierta(x, d.fecha)
        t = _linea(x, d.linea)
        _cabe(x, t, d.kilos, 'la merma')
        fila = {'linea': d.linea, 'fecha': fecha, 'tipo': d.tipo, 'kilos': d.kilos, 'documento_id': None, 'almacen': None, 'item_id': None, 'importe': None}
        if d.almacen:
            if not eventos.habilitado(conn, 'almacenes', fecha):
                raise ErrorNegocio(409, 'MODULO', 'lo que vuelve al almacén entra por el kárdex: la empresa no tiene contratado el módulo Almacenes')
            if d.tipo == 'devolucion_primera':
                item_id = t['item_id']
                importe = (t['costo'] * d.kilos / t['atendido']).quantize(Decimal('0.01'))
                tipo, evento, glosa = 'DTL', 'manufactura.devolucion_tela', f"Devolución de primera de {t['tela']}"
            else:
                i = repo.item(conn, d.item_id)
                if i is None:
                    raise ErrorNegocio(404, 'NO_EXISTE', f'ítem inexistente: {d.item_id}')
                item_id, importe = i['id'], (d.kilos * d.valor_kilo).quantize(Decimal('0.01'))
                tipo, evento, glosa = 'DSP', 'manufactura.desperdicio', f"{'Retazo' if d.tipo == 'retazo' else 'Punta'} de {t['tela']} como {i['codigo']}"
            if importe <= 0:
                raise ErrorNegocio(422, 'DATOS', 'lo que vuelve al almacén tiene que tener valor')
            doc = repo.documento(conn, tipo, fecha)
            eventos.publicar(conn, evento, doc, {
                'kardex': [{'linea': 1, 'tipo': 'ingreso', 'item_id': item_id, 'almacen': d.almacen, 'cantidad': str(d.kilos), 'costo': str(importe),
                            'objeto_id': repo.objeto_op(conn, x['op_id']), 'rebaja_objeto': True}],
                'glosa': f"{glosa} del corte {x['registro']} ({t['componente']}) de la OP {x['op']}"[:200]}, fecha, solo=('almacenes', 'contabilidad'))
            fila.update(documento_id=doc, almacen=d.almacen, item_id=item_id, importe=importe)
        repo.mermar(conn, corte_id, fila)
        return repo.corte(conn, corte_id)


@router.post('/cortes/{corte_id}/cierre')
def cerrar(d: Cierre, corte_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    """Se cierra la orden de corte cuando cada componente tiene tela atendida y tendida. Lo que queda sin explicar es la merma invisible."""
    with transaccion(token) as conn:
        _abrir(conn, d.fecha.isoformat(), submodulo='corte')
        x = _corte(conn, corte_id)
        _abierta(x, d.fecha)
        if faltan := [t['componente'] for t in x['telas'] if t['tendido'] == 0]:
            raise ErrorNegocio(409, 'PENDIENTE', f"falta tender: {', '.join(faltan)}")
        repo.cerrar(conn, corte_id, d.fecha.isoformat())
        return repo.corte(conn, corte_id)

