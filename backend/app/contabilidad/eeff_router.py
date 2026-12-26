"""Estados financieros (D-249, D-253): Estado de Situación Financiera y Estado de Resultados a una fecha, y la asignación de las cuentas a
los rubros de la tabla 34 (catálogo 01, SMV - Sector Diversas) que el contador cambia a su criterio. D-253: flujos de efectivo (directo e
indirecto), cambios en el patrimonio y resultados integrales; la asignación de las contrapartidas del efectivo a los rubros de flujos y los
datos bancarios de las cuentas de efectivo para el 3.2. D-254: títulos de la cuenta 30 (3.8) y capital y accionistas (3.16)."""
from decimal import Decimal

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, ConfigDict, Field

from app.comun.errores import ErrorNegocio
from app.comun.sesion import token_actual
from app.contabilidad import eeff
from app.contabilidad import eeff_complementarios as comp
from app.contabilidad import repositorio as repo
from app.contabilidad.ple_libro3 import FECHA_RE, _fecha, complementarios
from app.contabilidad.ple_validacion import TABLA_3
from app.db import transaccion
from app.plataforma import eventos

router = APIRouter(prefix='/api/contabilidad/eeff', tags=['contabilidad'])


class Rubro(BaseModel):
    model_config = ConfigDict(extra='forbid')
    prefijo: str = Field(pattern=r'^[1-9][0-9]{0,5}$')
    codigo: str = Field(pattern=r'^[12]D0[1-7][0-9]{2}$|^2D01ST$')
    codigo_contrario: str | None = Field(default=None, pattern=r'^1D0[1-7][0-9]{2}$')


class Rubros(BaseModel):
    model_config = ConfigDict(extra='forbid')
    rubros: list[Rubro] = Field(min_length=1, max_length=500)


class CuentaEfectivo(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)
    cuenta: str = Field(pattern=r'^10[0-9]{1,22}$')
    entidad: str = Field(pattern=r'^[0-9]{2}$')
    numero: str = Field(pattern=r'^[0-9A-Za-z-]{1,30}$')
    moneda: str = Field(pattern=r'^(PEN|USD|EUR)$')


class CuentasEfectivo(BaseModel):
    model_config = ConfigDict(extra='forbid')
    cuentas: list[CuentaEfectivo] = Field(max_length=200)


class RubroFlujo(BaseModel):
    model_config = ConfigDict(extra='forbid')
    prefijo: str = Field(pattern=r'^[1-9][0-9]{0,5}$')
    cobro: str = Field(pattern=r'^3D0[1-4][0-9]{2}$')
    pago: str = Field(pattern=r'^3D0[1-4][0-9]{2}$')


class RubrosFlujo(BaseModel):
    model_config = ConfigDict(extra='forbid')
    rubros: list[RubroFlujo] = Field(max_length=500)


class Titulo(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)
    cuenta: str = Field(pattern=r'^30[0-9]{4}$')
    emisor_id: str = Field(pattern=r'^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$')
    tipo: str = Field(pattern=r'^(0[1-9]|10|99)$')
    valor_nominal: Decimal = Field(gt=0, max_digits=14, decimal_places=2)
    cantidad: int = Field(gt=0, lt=10 ** 12)
    cuenta_desvalorizacion: str | None = Field(default=None, pattern=r'^[0-9]{6}$')


class Titulos(BaseModel):
    model_config = ConfigDict(extra='forbid')
    titulos: list[Titulo] = Field(max_length=500)


class Capital(BaseModel):
    model_config = ConfigDict(extra='forbid')
    valor_nominal: Decimal = Field(gt=0, max_digits=14, decimal_places=2)
    suscritas: int = Field(gt=0, lt=10 ** 12)
    pagadas: int = Field(ge=0, lt=10 ** 12)


class Accionista(BaseModel):
    model_config = ConfigDict(extra='forbid')
    tercero_id: str = Field(pattern=r'^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$')
    tipo: str = Field(pattern=r'^0[1-4]$')
    acciones: int = Field(gt=0, lt=10 ** 12)


class CapitalAccionistas(BaseModel):
    model_config = ConfigDict(extra='forbid')
    capital: Capital | None
    accionistas: list[Accionista] = Field(max_length=500)


NOMBRES_FLUJO = {c: n for c, n, _ in comp.DIRECTO}
TIPOS_TITULO = {'01': 'Valores emitidos o garantizados por el Estado', '02': 'Valores emitidos o garantizados por el sistema financiero',
                '03': 'Valores emitidos por la empresa', '04': 'Otros instrumentos financieros representativos de deuda',
                '05': 'Certificados de suscripción preferente', '06': 'Acciones representativas de capital social', '07': 'Acciones de inversión',
                '08': 'Certificado de participación de fondos', '09': 'Asociaciones en participación y consorcios',
                '10': 'Otros instrumentos financieros representativos de derecho patrimonial', '99': 'Otros títulos'}
TIPOS_ACCION = {'01': 'Acciones con derecho a voto', '02': 'Acciones sin derecho a voto', '03': 'Participaciones', '04': 'Otros'}


def _titulos(conn) -> list[dict]:
    return [{'cuenta': x['cuenta'], 'emisor_id': x['emisor_id'], 'emisor': x['nombre'], 'documento': x['numero_documento'], 'tipo': x['tipo'],
             'nombre_tipo': TIPOS_TITULO[x['tipo']], 'valor_nominal': format(x['valor_nominal'], '.2f'), 'cantidad': int(x['cantidad']),
             'cuenta_desvalorizacion': x['cuenta_desvalorizacion']} for x in repo.titulos(conn)]


def _capital(conn) -> dict:
    c = repo.capital(conn)
    acc = repo.accionistas(conn)
    total = Decimal(c['suscritas']) if c else Decimal(0)
    return {'capital': {'valor_nominal': format(c['valor_nominal'], '.2f'), 'suscritas': int(c['suscritas']), 'pagadas': int(c['pagadas'])} if c else None,
            'accionistas': [{'tercero_id': x['tercero_id'], 'nombre': x['nombre'], 'documento': x['numero_documento'], 'tipo': x['tipo'],
                             'nombre_tipo': TIPOS_ACCION[x['tipo']], 'acciones': int(x['acciones']),
                             'porcentaje': format((Decimal(x['acciones']) * 100 / total).quantize(Decimal('0.00000001')), 'f') if total else None} for x in acc]}


def _modulo(conn, f: str) -> None:
    if not eventos.habilitado(conn, 'contabilidad', f):
        raise ErrorNegocio(403, 'MODULO', 'la empresa no tiene contratado el módulo Contabilidad')


@router.get('')
def estados(fecha: str = Query(pattern=FECHA_RE), token: str = Depends(token_actual)) -> dict:
    """Los dos estados a la fecha, con subtotales y totales, el resultado del ejercicio, si cuadran y las cuentas sin rubro."""
    f = _fecha(fecha)
    with transaccion(token) as conn:
        _modulo(conn, f)
        return {'fecha': f, **eeff.estados(repo.saldos_cuentas(conn, f), repo.rubros_eeff(conn))}


@router.get('/rubros')
def rubros(token: str = Depends(token_actual)) -> list[dict]:
    with transaccion(token) as conn:
        return [{**r, 'nombre': eeff.NOMBRES[r['codigo']]} for r in repo.rubros_eeff(conn)]


@router.put('/rubros')
def cambiar_rubros(d: Rubros, token: str = Depends(token_actual)) -> list[dict]:
    """Reemplaza la asignación completa de la empresa."""
    lista = [x.model_dump() for x in d.rubros]
    fallas = eeff.errores_rubros(lista)
    if fallas:
        raise ErrorNegocio(422, 'DATOS', fallas[0])
    with transaccion(token) as conn:
        repo.reemplazar_rubros_eeff(conn, lista)
        return [{**r, 'nombre': eeff.NOMBRES[r['codigo']]} for r in repo.rubros_eeff(conn)]


@router.get('/complementarios')
def estados_complementarios(fecha: str = Query(pattern=FECHA_RE), token: str = Depends(token_actual)) -> dict:
    """Flujos de efectivo por el método directo e indirecto, cambios en el patrimonio y resultados integrales a la fecha, y si cuadran."""
    f = _fecha(fecha)
    with transaccion(token) as conn:
        _modulo(conn, f)
        return {'fecha': f, **complementarios(conn, f)}


@router.get('/cuentas-efectivo')
def cuentas_efectivo(token: str = Depends(token_actual)) -> list[dict]:
    with transaccion(token) as conn:
        return repo.cuentas_efectivo(conn)


@router.put('/cuentas-efectivo')
def cambiar_cuentas_efectivo(d: CuentasEfectivo, token: str = Depends(token_actual)) -> list[dict]:
    """Reemplaza la entidad financiera (tabla 3), el número y la moneda de las cuentas de efectivo (3.2)."""
    lista = [x.model_dump() for x in d.cuentas]
    for c in lista:
        if c['entidad'] not in TABLA_3:
            raise ErrorNegocio(422, 'DATOS', f"{c['cuenta']}: la entidad {c['entidad']} no está en la tabla 3")
        if (c['entidad'] == '99') != (c['numero'] == '-'):
            raise ErrorNegocio(422, 'DATOS', f"{c['cuenta']}: el efectivo (entidad 99) va con «-»; la cuenta de un banco, con su número")
    if len({c['cuenta'] for c in lista}) != len(lista):
        raise ErrorNegocio(422, 'DATOS', 'una cuenta va una sola vez')
    with transaccion(token) as conn:
        repo.reemplazar_cuentas_efectivo(conn, lista)
        return repo.cuentas_efectivo(conn)


@router.get('/rubros-flujo')
def rubros_flujo(token: str = Depends(token_actual)) -> dict:
    """La asignación de la empresa o, si no la registró, la del PCGE que usa NEX.IA."""
    with transaccion(token) as conn:
        propia = repo.rubros_flujo(conn)
    lista = propia or [{'prefijo': p, 'cobro': c, 'pago': g} for p, c, g in comp.FLUJO_PCGE]
    return {'propia': bool(propia), 'rubros': [{**r, 'nombre_cobro': NOMBRES_FLUJO[r['cobro']], 'nombre_pago': NOMBRES_FLUJO[r['pago']]} for r in lista]}


@router.put('/rubros-flujo')
def cambiar_rubros_flujo(d: RubrosFlujo, token: str = Depends(token_actual)) -> dict:
    """Reemplaza la asignación; una lista vacía vuelve a la del PCGE."""
    lista = [x.model_dump() for x in d.rubros]
    fallas = comp.errores_flujo(lista)
    if fallas:
        raise ErrorNegocio(422, 'DATOS', fallas[0])
    with transaccion(token) as conn:
        repo.reemplazar_rubros_flujo(conn, lista)
    return rubros_flujo(token)


@router.get('/titulos')
def titulos(token: str = Depends(token_actual)) -> list[dict]:
    with transaccion(token) as conn:
        return _titulos(conn)


@router.put('/titulos')
def cambiar_titulos(d: Titulos, token: str = Depends(token_actual)) -> list[dict]:
    """Reemplaza los títulos de inversión de la cuenta 30 por cuenta y emisor (3.8)."""
    lista = [{**x.model_dump(), 'emisor_id': x.emisor_id.lower()} for x in d.titulos]
    if len({(x['cuenta'], x['emisor_id']) for x in lista}) != len(lista):
        raise ErrorNegocio(422, 'DATOS', 'un título va una sola vez por cuenta y emisor')
    with transaccion(token) as conn:
        faltan = {x['emisor_id'] for x in lista} - repo.terceros_existentes(conn, [x['emisor_id'] for x in lista])
        if faltan:
            raise ErrorNegocio(404, 'DATOS', 'el emisor no está registrado como tercero')
        repo.reemplazar_titulos(conn, lista)
        return _titulos(conn)


@router.get('/capital')
def capital(token: str = Depends(token_actual)) -> dict:
    with transaccion(token) as conn:
        return _capital(conn)


@router.put('/capital')
def cambiar_capital(d: CapitalAccionistas, token: str = Depends(token_actual)) -> dict:
    """Reemplaza el valor nominal, las acciones suscritas y pagadas y los accionistas o socios (3.16)."""
    acc = [{**x.model_dump(), 'tercero_id': x.tercero_id.lower()} for x in d.accionistas]
    cap = d.capital.model_dump() if d.capital else None
    if cap and cap['pagadas'] > cap['suscritas']:
        raise ErrorNegocio(422, 'DATOS', 'las acciones pagadas no pueden superar a las suscritas')
    if acc and not cap:
        raise ErrorNegocio(422, 'DATOS', 'registre el valor nominal y las acciones suscritas antes que los accionistas')
    if len({(x['tercero_id'], x['tipo']) for x in acc}) != len(acc):
        raise ErrorNegocio(422, 'DATOS', 'un accionista va una sola vez por tipo de acción')
    if acc and sum(x['acciones'] for x in acc) != cap['suscritas']:
        raise ErrorNegocio(422, 'DATOS', 'la suma de las acciones de los accionistas debe ser el total de acciones suscritas')
    with transaccion(token) as conn:
        faltan = {x['tercero_id'] for x in acc} - repo.terceros_existentes(conn, [x['tercero_id'] for x in acc])
        if faltan:
            raise ErrorNegocio(404, 'DATOS', 'el accionista no está registrado como tercero')
        repo.reemplazar_capital(conn, cap, acc)
        return _capital(conn)
