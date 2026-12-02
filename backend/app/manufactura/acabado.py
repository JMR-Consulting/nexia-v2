"""NEXIA Manufactura M.5: acabado y empaque (D-165).

Planchado, etiquetado y embolsado son etapas de la ruta de la OP con su avance. Acabado agrega la distribución de la OP por color y talla, el
empaque por rangos de cajas iguales (el formato del packing list de Comercial: cajas, prendas por caja, pesos y medidas) y los saldos de
primera, excedente de primera calidad que no se embarca y que registra Acabados (D-022). Lo empacado más los saldos no pasa de lo programado
por talla ni de lo terminado bueno en la última etapa de la ruta."""
from datetime import date
from decimal import Decimal

from fastapi import APIRouter, Depends, Path
from pydantic import Field, model_validator

from app.comun.errores import ErrorNegocio
from app.comun.sesion import token_actual
from app.db import transaccion
from app.manufactura import repositorio_acabado as repo
from app.manufactura.pedidos import avisar
from app.manufactura.router import UUID_RE, Estricto, _abrir, _op

router = APIRouter(prefix='/api/manufactura', tags=['manufactura'])
COLOR = dict(min_length=1, max_length=40, pattern=r'^[A-Za-z0-9ÁÉÍÓÚÑáéíóúñ ./-]+$')
TALLA = dict(min_length=1, max_length=10, pattern=r'^[A-Za-z0-9./-]+$')


class Talla(Estricto):
    color: str = Field(**COLOR)
    talla: str = Field(**TALLA)
    cantidad: int = Field(gt=0, le=10_000_000)

    @model_validator(mode='after')
    def mayusculas(self):
        self.color, self.talla = self.color.upper(), self.talla.upper()
        return self


class Tallas(Estricto):
    tallas: list[Talla] = Field(min_length=1, max_length=300)

    @model_validator(mode='after')
    def sin_repetir(self):
        claves = [(t.color, t.talla) for t in self.tallas]
        if len(set(claves)) < len(claves):
            raise ValueError('cada color y talla va una sola vez')
        return self


class Caja(Estricto):
    desde: int = Field(ge=1, le=99999)
    hasta: int = Field(ge=1, le=99999)
    color: str = Field(**COLOR)
    talla: str = Field(**TALLA)
    prendas_caja: int = Field(ge=1, le=10000)
    peso_neto: Decimal = Field(gt=0, max_digits=9, decimal_places=3)
    peso_bruto: Decimal = Field(gt=0, max_digits=9, decimal_places=3)
    largo: Decimal = Field(gt=0, max_digits=6, decimal_places=1)
    ancho: Decimal = Field(gt=0, max_digits=6, decimal_places=1)
    alto: Decimal = Field(gt=0, max_digits=6, decimal_places=1)

    @model_validator(mode='after')
    def coherente(self):
        if self.hasta < self.desde:
            raise ValueError('la caja final no puede ser menor que la inicial')
        if self.peso_bruto < self.peso_neto:
            raise ValueError('el peso bruto no puede ser menor que el neto')
        self.color, self.talla = self.color.upper(), self.talla.upper()
        return self


class Empaque(Estricto):
    fecha: date
    cajas: list[Caja] = Field(min_length=1, max_length=200)


class Saldo(Estricto):
    fecha: date
    color: str = Field(**COLOR)
    talla: str = Field(**TALLA)
    cantidad: int = Field(gt=0, le=10_000_000)
    motivo: str | None = Field(default=None, min_length=3, max_length=200)

    @model_validator(mode='after')
    def mayusculas(self):
        self.color, self.talla = self.color.upper(), self.talla.upper()
        return self


def _vigente(x: dict) -> None:
    if x['estado'] not in ('abierta', 'en_proceso'):
        raise ErrorNegocio(409, 'ESTADO', f"la OP {x['registro']} está {x['estado'].replace('_', ' ')}")


def _cabe(conn, x: dict, nuevo: dict[tuple, int]) -> None:
    """Lo empacado más los saldos no pasa de lo programado por talla ni de lo terminado bueno en la última etapa."""
    a = repo.acabado(conn, x['id'])
    if not a['tallas']:
        raise ErrorNegocio(409, 'PENDIENTE', f"la OP {x['registro']} no tiene su distribución por color y talla")
    por = {(t['color'], t['talla']): t for t in a['tallas']}
    if faltan := [f'{c} {t}' for c, t in nuevo if (c, t) not in por]:
        raise ErrorNegocio(422, 'DATOS', f"la OP {x['registro']} no tiene programado: {', '.join(faltan)}")
    if pasan := [f"{c} {t} (quedan {por[(c, t)]['falta']}, trae {q})" for (c, t), q in nuevo.items() if q > por[(c, t)]['falta']]:
        raise ErrorNegocio(422, 'DATOS', f"pasa de lo programado: {', '.join(pasan)}")
    terminadas, hechas = x['ruta'][-1]['sale'], a['totales']['empacado'] + a['totales']['saldo'] + sum(nuevo.values())
    if hechas > terminadas:
        raise ErrorNegocio(422, 'DATOS', f"empacado y saldos llegarían a {hechas} y en {x['ruta'][-1]['nombre']} salen terminadas {terminadas.normalize():f}")


@router.put('/ops/{op_id}/tallas')
def tallas(d: Tallas, op_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    """Distribución de la OP por color y talla; suma la cantidad de la OP. Se cambia mientras no haya cajas ni saldos."""
    with transaccion(token) as conn:
        _abrir(conn, date.today().isoformat())
        x = _op(conn, op_id)
        _vigente(x)
        if sum(t.cantidad for t in d.tallas) != x['cantidad']:
            raise ErrorNegocio(422, 'DATOS', f"la distribución suma {sum(t.cantidad for t in d.tallas)} y la OP {x['registro']} es de {x['cantidad'].normalize():f}")
        if repo.tallas_registradas(conn, op_id):
            raise ErrorNegocio(409, 'ESTADO', f"la OP {x['registro']} ya tiene cajas o saldos: su distribución por talla no se cambia")
        repo.reemplazar_tallas(conn, op_id, [t.model_dump() for t in d.tallas])
        return repo.acabado(conn, op_id)


@router.get('/ops/{op_id}/acabado')
def ver(op_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        _abrir(conn, date.today().isoformat(), permiso=False)
        _op(conn, op_id)
        return repo.acabado(conn, op_id)


@router.post('/ops/{op_id}/cajas', status_code=201)
def empacar(d: Empaque, op_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    """Empaque por rangos de cajas iguales: numeración única dentro de la OP, sin cruzarse con cajas ya registradas."""
    with transaccion(token) as conn:
        _abrir(conn, d.fecha.isoformat(), submodulo='acabado')
        x = _op(conn, op_id)
        _vigente(x)
        if d.fecha < date.fromisoformat(x['fecha']):
            raise ErrorNegocio(422, 'DATOS', 'el empaque no puede ser anterior a la OP')
        rangos = sorted([(c['desde'], c['hasta']) for c in repo.cajas_ocupadas(conn, op_id)] + [(c.desde, c.hasta) for c in d.cajas])
        if cruces := [f'{b[0]}-{b[1]}' for a, b in zip(rangos, rangos[1:]) if b[0] <= a[1]]:
            raise ErrorNegocio(409, 'CONFLICTO', f"cajas ya numeradas en la OP {x['registro']}: {', '.join(cruces)}")
        nuevo: dict[tuple, int] = {}
        for c in d.cajas:
            nuevo[(c.color, c.talla)] = nuevo.get((c.color, c.talla), 0) + (c.hasta - c.desde + 1) * c.prendas_caja
        _cabe(conn, x, nuevo)
        repo.empacar(conn, op_id, d.fecha.isoformat(), [c.model_dump() for c in d.cajas])
        avisar(conn, op_id, d.fecha.isoformat())                         # D-167: Comercial sigue lo empacado de su pedido
        return repo.acabado(conn, op_id)


@router.post('/ops/{op_id}/saldos', status_code=201)
def saldar(d: Saldo, op_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    """Saldo de primera: excedente de primera calidad que no se embarca (D-022)."""
    with transaccion(token) as conn:
        _abrir(conn, d.fecha.isoformat(), submodulo='acabado')
        x = _op(conn, op_id)
        _vigente(x)
        if d.fecha < date.fromisoformat(x['fecha']):
            raise ErrorNegocio(422, 'DATOS', 'el saldo no puede ser anterior a la OP')
        _cabe(conn, x, {(d.color, d.talla): d.cantidad})
        repo.saldar(conn, op_id, {**d.model_dump(), 'fecha': d.fecha.isoformat()})
        return repo.acabado(conn, op_id)
