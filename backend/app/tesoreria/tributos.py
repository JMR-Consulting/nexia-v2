"""Pago de tributos (D-232): el pago del PDT 621 (IGV y pago a cuenta de la renta de tercera), de la PLAME (EsSalud, ONP, renta de quinta)
o de una boleta 1662 (retenciones de cuarta, entre otros) sale del banco con su asiento: cargo al tributo por pagar de cada concepto y abono
al banco, según la plantilla tesoreria.pago_tributo, configurable (D-213). SUNAT cobra en soles: la cuenta debe ser en soles.
D-233: cada concepto se registra con el importe del libro (con céntimos); SUNAT cobra cada tributo en soles enteros (redondeo al entero más
cercano, medio sol hacia arriba) y la diferencia va a 659902 si se pagó más o a 759904 si se pagó menos."""
from decimal import ROUND_HALF_UP, Decimal
from typing import Literal

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.comun.errores import ErrorNegocio
from app.comun.sesion import token_actual
from app.db import transaccion
from app.plataforma import eventos
from app.tesoreria import repositorio as repo
from app.tesoreria import repositorio_tributos as trib

router = APIRouter(prefix='/api/tesoreria', tags=['tesoreria'])
UUID_RE = r'^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$'
PERIODO_RE = r'^[0-9]{4}-(0[1-9]|1[0-2])$'
CONCEPTO = {'igv': 'IGV', 'renta_tercera': 'Renta de tercera (pago a cuenta)', 'renta_cuarta': 'Retenciones de cuarta', 'renta_quinta': 'Renta de quinta',
            'essalud': 'EsSalud', 'onp': 'ONP'}
FORMULARIO = {'621': ('igv', 'renta_tercera'), '601': ('essalud', 'onp', 'renta_quinta', 'renta_cuarta'), '1662': tuple(CONCEPTO)}
Importe = Field(default=None, gt=0, max_digits=14, decimal_places=2)


class Conceptos(BaseModel):
    model_config = ConfigDict(extra='forbid')
    igv: Decimal | None = Importe
    renta_tercera: Decimal | None = Importe
    renta_cuarta: Decimal | None = Importe
    renta_quinta: Decimal | None = Importe
    essalud: Decimal | None = Importe
    onp: Decimal | None = Importe


class PagoTributo(BaseModel):
    model_config = ConfigDict(extra='forbid')
    cuenta_id: str = Field(pattern=UUID_RE)
    fecha: str = Field(pattern=r'^[0-9]{4}-[0-9]{2}-[0-9]{2}$')
    formulario: Literal['621', '601', '1662']
    periodo: str = Field(pattern=PERIODO_RE)
    numero_orden: str | None = Field(default=None, pattern=r'^[0-9]{6,15}$')
    operacion: str | None = Field(default=None, min_length=1, max_length=40)
    conceptos: Conceptos

    @model_validator(mode='after')
    def _conceptos(self):
        dados = {k: v for k, v in self.conceptos.model_dump().items() if v is not None}
        if not dados:
            raise ValueError('indique al menos un concepto con su importe')
        ajenos = [CONCEPTO[k] for k in dados if k not in FORMULARIO[self.formulario]]
        if ajenos:
            raise ValueError(f"el formulario {self.formulario} no paga {', '.join(ajenos)}")
        return self


@router.post('/tributos', status_code=201)
def pagar(d: PagoTributo, token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        repo.exigir_permiso(conn, 'tesoreria.movimiento.registrar')
        c = repo.cuenta(conn, d.cuenta_id)
        if c is None:
            raise ErrorNegocio(404, 'NO_EXISTE', 'cuenta inexistente')
        if c['moneda'] != 'PEN':
            raise ErrorNegocio(422, 'DATOS', f"SUNAT cobra en soles: la cuenta {c['codigo']} es en {c['moneda']}")
        if eventos.habilitado(conn, 'contabilidad', d.fecha) and not c['cuenta_contable']:
            raise ErrorNegocio(422, 'DATOS', f"la cuenta {c['codigo']} no tiene su cuenta contable: asígnela para que el pago tenga asiento")
        conceptos = {k: format(v, 'f') for k, v in d.conceptos.model_dump().items() if v is not None}
        libro = sum((Decimal(v) for v in conceptos.values()), Decimal('0.00'))
        total = sum((Decimal(v).quantize(Decimal('1'), ROUND_HALF_UP) for v in conceptos.values()), Decimal('0')).quantize(Decimal('0.00'))
        redondeo = total - libro
        if total <= 0:
            raise ErrorNegocio(422, 'DATOS', 'redondeado a soles enteros, el pago queda en cero')
        i = trib.registrar(conn, d.cuenta_id, {'fecha': d.fecha, 'total': total, 'operacion': d.operacion, 'formulario': d.formulario,
                                                'periodo': d.periodo, 'numero_orden': d.numero_orden, 'conceptos': conceptos})
        if i is None:
            raise ErrorNegocio(409, 'CONFIGURACION', 'la empresa no tiene el tipo de documento TRI (pago de tributos) configurado')
        nombre = {'621': 'PDT 621', '601': 'PLAME', '1662': 'Boleta 1662'}[d.formulario]
        ajuste = {'redondeo_gasto': format(redondeo, 'f')} if redondeo > 0 else {'redondeo_ingreso': format(-redondeo, 'f')} if redondeo < 0 else {}
        _, r = eventos.publicar(conn, 'tesoreria.pago_tributo', i, {**conceptos, **ajuste, 'banco': format(total, 'f'), 'cuenta_banco': c['cuenta_contable'],
                                                                     'glosa': f'{nombre} {d.periodo} · {c["codigo"]}'}, d.fecha)
        if 'contabilidad' in r and r['contabilidad']['asiento_id'] is None:
            raise ErrorNegocio(409, 'SIN_ASIENTO', 'el pago de tributos no genera asiento con la plantilla vigente')
        return next(x for x in trib.tributos(conn, d.periodo) if x['id'] == i)


@router.get('/tributos')
def listar(periodo: str | None = Query(default=None, pattern=PERIODO_RE), token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        return trib.tributos(conn, periodo)
