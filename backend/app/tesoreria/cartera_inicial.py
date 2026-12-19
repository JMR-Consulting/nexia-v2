"""Cartera inicial al corte (D-224): comprobantes por cobrar y por pagar pendientes cuando la empresa empieza en NEX.IA.

Cada comprobante pendiente entra como un documento de Tesorería (CIN) que publica su cartera; Tesorería la arma con su propio suscriptor
(D-013) y luego se cobra o se paga como cualquier comprobante. No genera asiento: el saldo contable de las cuentas 12 y 42 viene del asiento
de apertura, como el inventario inicial (SII). Todo o nada: si un tercero no existe o un comprobante ya está en la cartera, no entra ninguno.
"""
from datetime import date
from decimal import Decimal
from typing import Literal

from fastapi import APIRouter, Depends
from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.comun.errores import ErrorNegocio
from app.comun.sesion import token_actual
from app.db import filas, transaccion, valor
from app.plataforma import eventos
from app.tesoreria import repositorio as repo

router = APIRouter(prefix='/api/tesoreria', tags=['tesoreria'])


class Estricto(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)


class Pendiente(Estricto):
    lado: Literal['cobrar', 'pagar']
    documento: str = Field(pattern=r'^[0-9A-Z]{8,15}$')                        # RUC o documento del tercero, ya registrado
    tipo: Literal['01', '02', '03', '08']                                        # factura, recibo por honorarios, boleta, nota de débito
    comprobante: str = Field(pattern=r'^[A-Z0-9]{1,4}-[0-9]{1,8}$')
    emision: date
    vencimiento: date | None = None
    moneda: Literal['PEN', 'USD']
    saldo: Decimal = Field(gt=0, max_digits=14, decimal_places=2)               # lo que falta cobrar o pagar al corte
    detraccion: Decimal | None = Field(default=None, gt=0, max_digits=14, decimal_places=2)   # en soles, aún no depositada

    @model_validator(mode='after')
    def _coherente(self):
        if self.vencimiento and self.vencimiento < self.emision:
            raise ValueError(f'{self.comprobante}: el vencimiento es anterior a la emisión')
        if self.tipo == '02' and self.lado != 'pagar':
            raise ValueError(f'{self.comprobante}: el recibo por honorarios solo va por pagar')
        return self


class Carga(Estricto):
    corte: date                                                                  # día anterior al inicio en NEX.IA
    tipo_cambio: Decimal | None = Field(default=None, gt=0, max_digits=12, decimal_places=6)   # de cierre al corte, si hay comprobantes en dólares
    documentos: list[Pendiente] = Field(min_length=1, max_length=5000)

    @model_validator(mode='after')
    def _validar(self):
        claves, repetidos = set(), []
        for d in self.documentos:
            k = (d.lado, d.documento, d.comprobante)
            if k in claves:
                repetidos.append(d.comprobante)
            claves.add(k)
            if d.emision > self.corte:
                raise ValueError(f'{d.comprobante}: la emisión es posterior al corte')
        if repetidos:
            raise ValueError(f"comprobantes repetidos en la carga: {', '.join(sorted(set(repetidos)))}")
        if self.tipo_cambio is None and any(d.moneda == 'USD' for d in self.documentos):
            raise ValueError('los comprobantes en dólares exigen el tipo de cambio de cierre al corte')
        return self


@router.post('/cartera-inicial', status_code=201)
def cargar(d: Carga, token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        repo.exigir_permiso(conn, 'tesoreria.movimiento.registrar')
        docs = sorted({x.documento for x in d.documentos})
        terceros = {r['numero_documento']: r['id'] for r in filas(conn, """SELECT numero_documento, id::text AS id FROM tercero
                                                                           WHERE numero_documento = ANY(:n)""", n=docs)}
        faltan = [n for n in docs if n not in terceros]
        if faltan:
            raise ErrorNegocio(422, 'DATOS', f"terceros no registrados: {', '.join(faltan[:20])}")
        ya = [r['comprobante'] for r in filas(conn, """SELECT DISTINCT d.comprobante FROM tes_documento d JOIN tercero t ON t.empresa_id = d.empresa_id AND t.id = d.tercero_id
                                                       WHERE (d.lado, t.numero_documento, d.comprobante) IN (SELECT * FROM unnest(CAST(:l AS text[]), CAST(:n AS text[]),
                                                                                                                       CAST(:c AS text[])))
                                                       ORDER BY d.comprobante""",
                                              l=[x.lado for x in d.documentos], n=[x.documento for x in d.documentos], c=[x.comprobante for x in d.documentos])]
        if ya:
            raise ErrorNegocio(409, 'EXISTE', f"ya están en la cartera: {', '.join(ya[:20])}")
        fecha, totales = d.corte.isoformat(), {}
        for x in d.documentos:
            doc = valor(conn, """INSERT INTO documento (empresa_id, tipo_documento_id, fecha_operativa, moneda, tipo_cambio)
                                 SELECT app_empresa_id(), id, CAST(:f AS date), :m, :tc FROM tipo_documento WHERE codigo = 'CIN' RETURNING id::text""",
                        f=fecha, m=x.moneda, tc=d.tipo_cambio if x.moneda == 'USD' else None)
            if doc is None:
                raise ErrorNegocio(409, 'CONFIGURACION', 'la empresa no tiene el tipo de documento CIN (cartera inicial) configurado')
            valor(conn, "SELECT documento_transicionar(CAST(:d AS uuid), 'confirmado', 'CIN')", d=doc)
            cartera = {'lado': x.lado, 'tercero_id': terceros[x.documento], 'comprobante': x.comprobante, 'fecha': x.emision.isoformat(),
                       'vencimiento': x.vencimiento.isoformat() if x.vencimiento else None, 'moneda': x.moneda, 'total': str(x.saldo), 'signo': 1,
                       'detraccion': str(x.detraccion) if x.detraccion else None, 'honorarios': x.tipo == '02'}
            # D-231: solo para Tesorería; Contabilidad no lleva asiento de la cartera inicial (lo pone la apertura) y su entrega quedaba pendiente para siempre
            eventos.publicar(conn, 'tesoreria.cartera_inicial', doc, {'cartera': cartera, 'glosa': f'Cartera inicial {x.comprobante}'}, fecha, solo=('tesoreria',))
            k = (x.lado, x.moneda)
            totales[k] = totales.get(k, Decimal('0.00')) + x.saldo
        return {'registrados': len(d.documentos), 'corte': fecha,
                'totales': [{'lado': l, 'moneda': m, 'saldo': s} for (l, m), s in sorted(totales.items())]}
