"""Contabilidad: plan de cuentas, periodos, asientos manuales, extorno y libros (diario, mayor, balance de comprobación)."""
import uuid
from datetime import date
from decimal import Decimal
from typing import Literal

from fastapi import APIRouter, Depends, Header, Path, Query
from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.comun.errores import ErrorNegocio
from app.comun.sesion import token_actual
from app.contabilidad import repositorio as repo
from app.db import transaccion

router = APIRouter(prefix='/api/contabilidad', tags=['contabilidad'])
UUID_RE = r'^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$'
PERIODO_RE = r'^[0-9]{4}-(0[1-9]|1[0-2])$'


class Estricto(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)


class CuentaNueva(Estricto):
    codigo: str = Field(pattern=r'^[0-9]{2,6}$')
    nombre: str = Field(min_length=3, max_length=150)
    naturaleza: Literal['deudora', 'acreedora']
    pide_anexo: Literal['tercero', 'objeto_costo', 'trabajador', 'documento'] | None = None
    pide_centro_costo: bool = False


class PeriodoNuevo(Estricto):
    periodo: str = Field(pattern=PERIODO_RE)


class Linea(Estricto):
    cuenta: str = Field(pattern=r'^[0-9]{6}$')
    cargo: Decimal = Field(default=Decimal(0), ge=0, max_digits=16, decimal_places=2)
    abono: Decimal = Field(default=Decimal(0), ge=0, max_digits=16, decimal_places=2)
    anexo_tipo: Literal['tercero', 'objeto_costo', 'trabajador', 'documento'] | None = None
    anexo_id: str | None = Field(default=None, pattern=UUID_RE)
    centro_costo: str | None = Field(default=None, max_length=20)
    importe_me: Decimal | None = Field(default=None, gt=0, max_digits=16, decimal_places=2)

    @model_validator(mode='after')
    def un_lado(self):
        if (self.cargo > 0) == (self.abono > 0):
            raise ValueError('cada línea lleva cargo o abono, no ambos ni ninguno')
        if (self.anexo_tipo is None) != (self.anexo_id is None):
            raise ValueError('anexo_tipo y anexo_id van juntos')
        return self


class AsientoManual(Estricto):
    fecha: date
    glosa: str = Field(min_length=3, max_length=300)
    moneda: str = Field(default='PEN', pattern=r'^[A-Z]{3}$')
    tipo_cambio: Decimal | None = Field(default=None, gt=0, max_digits=12, decimal_places=6)
    lineas: list[Linea] = Field(min_length=2, max_length=500)


class Extorno(Estricto):
    fecha: date
    glosa: str = Field(min_length=3, max_length=300)


@router.get('/cuentas')
def listar_cuentas(token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        return repo.cuentas(conn)


@router.post('/cuentas', status_code=201)
def crear_cuenta(datos: CuentaNueva, token: str = Depends(token_actual)):
    d = datos.model_dump()
    d['padre'] = None if len(datos.codigo) == 2 else datos.codigo[:2]
    with transaccion(token) as conn:
        if len(datos.codigo) > 3:   # el padre es la cuenta existente más larga que sea prefijo
            existentes = {c['codigo'] for c in repo.cuentas(conn)}
            d['padre'] = next((datos.codigo[:n] for n in range(len(datos.codigo) - 1, 1, -1) if datos.codigo[:n] in existentes), None)
            if d['padre'] is None:
                raise ErrorNegocio(422, 'DATOS', 'la cuenta no tiene una cuenta padre registrada')
        return repo.crear_cuenta(conn, d)


@router.get('/periodos')
def listar_periodos(token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        return repo.periodos(conn)


@router.post('/periodos', status_code=201)
def crear_periodo(datos: PeriodoNuevo, token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        repo.crear_periodo(conn, datos.periodo)
    return {'periodo': datos.periodo, 'estado': 'abierto'}


@router.post('/periodos/{periodo}/cierre')
def cerrar_periodo(periodo: str = Path(pattern=PERIODO_RE), token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        repo.cerrar_periodo(conn, periodo)
    return {'periodo': periodo, 'estado': 'cerrado'}


@router.get('/asientos')
def listar_asientos(periodo: str | None = Query(default=None, pattern=PERIODO_RE), token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        return repo.asientos(conn, periodo)


@router.get('/asientos/{asiento_id}')
def ver_asiento(asiento_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        a = repo.asiento(conn, asiento_id)
    if not a:
        raise ErrorNegocio(404, 'NO_EXISTE', 'asiento inexistente')
    return a


@router.post('/asientos', status_code=201)
def registrar_asiento(datos: AsientoManual, token: str = Depends(token_actual), idempotency_key: str | None = Header(default=None, max_length=80)):
    """Asiento manual: crea su documento (tipo AS), registra y contabiliza el asiento y confirma el documento en una transacción."""
    lineas = []
    for x in datos.lineas:
        ln = {'cuenta': x.cuenta, 'cargo': str(x.cargo), 'abono': str(x.abono), 'moneda': datos.moneda}
        if x.anexo_tipo:
            ln.update(anexo_tipo=x.anexo_tipo, anexo_id=x.anexo_id)
        if x.centro_costo:
            ln['cc'] = x.centro_costo
        if x.importe_me is not None:
            if datos.tipo_cambio is None:
                raise ErrorNegocio(422, 'DATOS', 'una línea en moneda extranjera exige tipo de cambio')
            ln.update(importe_me=str(x.importe_me), tc=str(datos.tipo_cambio))
        lineas.append(ln)
    clave = f'manual:{idempotency_key or uuid.uuid4()}'
    with transaccion(token) as conn:
        doc = repo.crear_documento_manual(conn, datos.fecha.isoformat(), datos.moneda, datos.tipo_cambio)
        if doc is None:
            raise ErrorNegocio(409, 'CONFIGURACION', 'la empresa no tiene el tipo de documento AS (asiento manual) configurado')
        asiento_id = repo.registrar_asiento(conn, clave, doc, datos.fecha.isoformat(), datos.glosa, lineas)
        # la línea económica va después del registro: así el rechazo por permiso o por Contabilidad suspendida
        # es el del asiento, y la línea se declara en la misma transacción, antes de confirmar
        repo.declarar_total(conn, doc, sum(x.cargo for x in datos.lineas))
        repo.confirmar_documento(conn, doc, 'MAN')
        return repo.asiento(conn, asiento_id)


@router.post('/asientos/{asiento_id}/extorno', status_code=201)
def extornar(datos: Extorno, asiento_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        nuevo = repo.extornar(conn, asiento_id, f'extorno:{asiento_id}', datos.fecha.isoformat(), datos.glosa)
        return repo.asiento(conn, nuevo)


@router.get('/diario')
def libro_diario(periodo: str = Query(pattern=PERIODO_RE), token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        return repo.diario(conn, periodo)


@router.get('/mayor')
def libro_mayor(cuenta: str = Query(pattern=r'^[0-9]{2,6}$'), periodo: str = Query(pattern=PERIODO_RE), token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        return repo.mayor(conn, cuenta, periodo)


@router.get('/balance')
def balance_comprobacion(periodo: str = Query(pattern=PERIODO_RE), nivel: int = Query(default=6, ge=2, le=6), token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        return repo.balance(conn, periodo, nivel)
