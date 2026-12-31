"""Planillas P.4c (D-175): ficha del trabajador y archivos de importación del T-Registro según el Anexo 3 de la Planilla Electrónica
(estructuras 4, 5 y 11, jul. 2023) y las Tablas Paramétricas del Anexo 2 al 30/11/2026.

- RP_RUC.ide (estructura 4): datos personales, celular, correo y dirección con UBIGEO.
- RP_RUC.tra (estructura 5): régimen laboral, situación educativa, ocupación, CUSPP, SCTR pensión, tipo de contrato, jornada, periodicidad,
  remuneración básica, situación, tipo de pago y categoría ocupacional.
- RP_RUC.per (estructura 11): período del vínculo (con su fin y motivo si cesó), tipo de trabajador, régimen de salud (con la EPS),
  régimen pensionario y SCTR salud.
Los datos que el contrato no tiene se guardan en la ficha del trabajador (pla_ficha)."""
from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from typing import Literal

from fastapi import APIRouter, Depends, Path, Query
from fastapi.responses import Response
from pydantic import Field, model_validator

from app.comun.errores import ErrorNegocio
from app.comun.sesion import lectura, token_actual
from app.db import transaccion
from app.planillas import repositorio as repo
from app.planillas.plame import TIPO_DOCUMENTO, texto
from app.planillas.router import UUID_RE, Estricto, _modulo

router = APIRouter(prefix='/api/planillas', dependencies=[Depends(lectura('planillas.planilla.consultar'))], tags=['planillas'])
REGIMEN_LABORAL = {'general': '01', 'pequena': '17', 'micro': '16', 'construccion': '21', 'agrario': '26'}             # tabla 33
CONTRATO = {'indeterminado': '1', 'inicio_actividad': '3', 'necesidad_mercado': '4', 'reconversion': '5', 'ocasional': '6', 'suplencia': '7',
            'emergencia': '8', 'especifico': '9', 'intermitente': '99', 'temporada': '99', 'exportacion': '12'}            # tabla 12
PENSION = {'ONP': '02', 'INTEGRA': '21', 'PROFUTURO': '23', 'PRIMA': '24', 'HABITAT': '25'}                             # tabla 11
TEXTO4 = Field(default=None, min_length=1, max_length=4, pattern=r'^[0-9A-Za-z -]+$')


class Ficha(Estricto):
    apellido_paterno: str = Field(min_length=1, max_length=40)
    apellido_materno: str | None = Field(default=None, min_length=1, max_length=40)
    nombres: str = Field(min_length=1, max_length=40)
    nacimiento: date
    sexo: Literal['1', '2']
    nacionalidad: str | None = Field(default=None, pattern=r'^[0-9]{4}$')
    pais_emisor: str | None = Field(default=None, pattern=r'^[A-Z]{3}$')
    celular: str = Field(pattern=r'^9[0-9]{8}$')
    correo: str = Field(max_length=50, pattern=r'^[^@\s]+@[^@\s]+\.[^@\s]{2,}$')
    via_tipo: str = Field(pattern=r'^[0-9]{1,2}$')
    via_nombre: str = Field(min_length=1, max_length=20)
    via_numero: str | None = TEXTO4
    departamento: str | None = TEXTO4
    interior: str | None = TEXTO4
    manzana: str | None = TEXTO4
    lote: str | None = TEXTO4
    kilometro: str | None = TEXTO4
    block: str | None = TEXTO4
    etapa: str | None = TEXTO4
    zona_tipo: str | None = Field(default=None, pattern=r'^[0-9]{1,2}$')
    zona_nombre: str | None = Field(default=None, min_length=1, max_length=20)
    referencia: str | None = Field(default=None, min_length=1, max_length=40)
    ubigeo: str = Field(pattern=r'^[0-9]{6}$')
    situacion_educativa: str = Field(pattern=r'^[0-9]{2}$')
    ocupacion: str = Field(pattern=r'^[0-9]{6}$')
    discapacidad: bool = False
    sindicalizado: bool = False
    jornada_atipica: bool = False
    jornada_maxima: bool = True
    nocturno: bool = False
    categoria_ocupacional: Literal['01', '02', '03']                                    # ejecutivo, obrero, empleado
    situacion_especial: str = Field(default='0', pattern=r'^[0-8]$')
    tipo_pago: Literal['1', '2', '3']                                                   # efectivo, depósito en cuenta, otros
    sctr_salud: Literal['1', '2'] | None = None
    sctr_pension: Literal['0', '1', '2'] = '0'
    eps: str | None = Field(default=None, pattern=r'^[1-7]$')

    @model_validator(mode='after')
    def coherente(self):
        if (self.zona_tipo is None) != (self.zona_nombre is None):
            raise ValueError('la zona va con su tipo y su nombre')
        if self.nacimiento >= date.today():
            raise ValueError('la fecha de nacimiento debe ser anterior a hoy')
        return self


def _f(d) -> str:
    return d.strftime('%d/%m/%Y') if d else ''


def _b(v: bool) -> str:
    return '1' if v else '0'


def tipo_trabajador(k: dict, f: dict) -> str:
    """Tabla 8: construcción civil 27, agrario Ley 31110 76; los demás según su categoría (ejecutivo 19, obrero 20, empleado 21)."""
    return {'construccion': '27', 'agrario': '76'}.get(k['regimen']) or {'01': '19', '02': '20', '03': '21'}[f['categoria_ocupacional']]


def salud(k: dict) -> str:
    """Tabla 32: EsSalud regular 00 (agrario 04), con EPS 01, SIS de la microempresa 21."""
    return {'eps': '01', 'sis': '21'}.get(k['salud']) or ('04' if k['regimen'] == 'agrario' else '00')


def identidad(k: dict, f: dict) -> list[str]:
    td = TIPO_DOCUMENTO.get(k['tipo_documento'])
    if td is None:
        raise ValueError(f"{k['nombre']}: su tipo de documento no se registra en el T-Registro")
    return [td, k['numero_documento'], f['pais_emisor'] or '' if td == '07' else '']


def ide(k: dict, f: dict) -> list[str]:
    td = identidad(k, f)
    return [*td, _f(f['nacimiento']), f['apellido_paterno'], f['apellido_materno'] or '', f['nombres'], f['sexo'],
            f['nacionalidad'] or '' if td[0] in ('04', '07') else '', '', f['celular'], f['correo'],
            f['via_tipo'], f['via_nombre'], *[f[c] or '' for c in ('via_numero', 'departamento', 'interior', 'manzana', 'lote', 'kilometro', 'block', 'etapa')],
            f['zona_tipo'] or '', f['zona_nombre'] or '', f['referencia'] or '', f['ubigeo'], *[''] * 14, '']


def tra(k: dict, f: dict, hoy: date) -> list[str]:
    tt = tipo_trabajador(k, f)
    contrato = '18' if k['pago'] == 'domicilio' else ('2' if k['modalidad'] == 'indeterminado' and k['parcial'] else CONTRATO[k['modalidad']])
    return [*identidad(k, f), REGIMEN_LABORAL[k['regimen']], f['situacion_educativa'], f['ocupacion'], _b(f['discapacidad']),
            k['cuspp'] or '' if k['pension'] == 'AFP' else '', '' if f['sctr_pension'] == '0' else f['sctr_pension'], contrato, _b(f['jornada_atipica']), _b(f['jornada_maxima']), _b(f['nocturno']),
            _b(f['sindicalizado']), '3' if k['regimen'] == 'construccion' or k['pago'] == 'jornal' else '1', format(Decimal(k['remuneracion']), '.2f'),
            '0' if k['cese'] and k['cese'] <= hoy else '1', '0', f['situacion_especial'], f['tipo_pago'],
            '' if tt in ('19', '20', '21') else f['categoria_ocupacional'], '0', '']


def per(k: dict, f: dict) -> list[list[str]]:
    td = identidad(k, f)
    if k['cese'] and not k['motivo_cese']:
        raise ValueError(f"{k['nombre']}: falta el motivo del cese (tabla 17)")
    if k['salud'] == 'eps' and not f['eps']:
        raise ValueError(f"{k['nombre']}: falta la EPS de su ficha (tabla 14)")
    inicio = _f(k['ingreso'])
    filas = [[*td, '1', '1', inicio, _f(k['cese']), k['motivo_cese'] or '' if k['cese'] else '', ''],
             [*td, '1', '2', inicio, '', tipo_trabajador(k, f), ''],
             [*td, '1', '3', inicio, '', salud(k), f['eps'] if k['salud'] == 'eps' else ''],
             [*td, '1', '4', inicio, '', PENSION[k['afp'] if k['pension'] == 'AFP' else 'ONP'], '']]
    if f['sctr_salud']:
        filas.append([*td, '1', '5', inicio, '', f['sctr_salud'], ''])
    return filas


@router.put('/trabajadores/{trabajador_id}/ficha')
def guardar_ficha(d: Ficha, trabajador_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    """Ficha del trabajador con los datos que pide el T-Registro."""
    with transaccion(token) as conn:
        repo.exigir_permiso(conn, 'planillas.trabajador.administrar')
        _modulo(conn)
        t = repo.trabajador_de_planilla(conn, trabajador_id)
        if t is None:
            raise ErrorNegocio(404, 'NO_EXISTE', 'trabajador inexistente')
        if t['tipo_documento'] in ('4', '7') and d.nacionalidad is None:
            raise ErrorNegocio(422, 'DATOS', 'con carné de extranjería o pasaporte va la nacionalidad (tabla 4)')
        if t['tipo_documento'] == '7' and d.pais_emisor is None:
            raise ErrorNegocio(422, 'DATOS', 'con pasaporte va el país emisor del documento (tabla 26)')
        if d.nocturno:
            _minimo_nocturno(conn, trabajador_id)
        repo.guardar_ficha(conn, trabajador_id, d.model_dump())
        return repo.ficha(conn, trabajador_id)


def _minimo_nocturno(conn, trabajador_id: str) -> None:
    """D-199: quien trabaja de noche (entre las 10 p. m. y las 6 a. m.) no puede percibir menos que la RMV más 35 % (D. S. 007-2002-TR, art. 8;
    D. S. 008-2002-TR, art. 11), en proporción a su jornada si es parcial. El jornal de construcción civil y el pago a destajo o a domicilio se rigen
    por su tabla o por lo producido: no se controlan aquí."""
    k = repo.contrato_vigente(conn, trabajador_id)
    if k is None or k['pago'] != 'mensual' or k['regimen'] == 'construccion':
        return
    par = repo.parametro_vigente(conn, date.today().isoformat())          # la RMV vigente hoy
    if par is None:
        return
    minimo = (par['rmv'] * Decimal('1.35') * min(Decimal('1'), k['horas_semana'] / Decimal('48'))).quantize(Decimal('0.01'), ROUND_HALF_UP)
    if k['remuneracion'] < minimo:
        raise ErrorNegocio(422, 'DATOS', f"el trabajador nocturno no puede ganar menos que la RMV más 35 %: S/ {minimo:,.2f} al mes por su jornada "
                                         f"(D. S. 007-2002-TR, art. 8); su contrato tiene S/ {k['remuneracion']:,.2f}")


@router.get('/trabajadores/{trabajador_id}/ficha')
def ver_ficha(trabajador_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        _modulo(conn)
        if repo.trabajador_de_planilla(conn, trabajador_id) is None:
            raise ErrorNegocio(404, 'NO_EXISTE', 'trabajador inexistente')
        f = repo.ficha(conn, trabajador_id)
        if f is None:
            raise ErrorNegocio(404, 'NO_EXISTE', 'el trabajador aún no tiene ficha del T-Registro')
        return f


@router.get('/t-registro/{archivo}')
def archivo_tregistro(archivo: Literal['ide', 'tra', 'per'] = Path(), desde: date | None = Query(default=None), token: str = Depends(token_actual)):
    """Archivo de importación del T-Registro (RP_RUC.ext) de los contratos con alta o baja desde la fecha; sin fecha, de todos."""
    with transaccion(token) as conn:
        _modulo(conn)
        contratos = repo.contratos_tregistro(conn, desde.isoformat() if desde else None)
        fichas = {k['trabajador_id']: repo.ficha(conn, k['trabajador_id']) for k in contratos}
        if faltan := sorted({k['nombre'] for k in contratos if fichas[k['trabajador_id']] is None}):
            raise ErrorNegocio(409, 'PENDIENTE', f"falta la ficha del T-Registro de: {', '.join(faltan)}")
        filas, hoy = [], date.today()
        ultimo = {k['trabajador_id']: k for k in contratos}                 # un registro por trabajador: su contrato más reciente
        try:
            if archivo == 'per':
                for k in contratos:
                    filas += per(k, fichas[k['trabajador_id']])
            else:
                for i, k in ultimo.items():
                    filas.append(ide(k, fichas[i]) if archivo == 'ide' else tra(k, fichas[i], hoy))
        except ValueError as ex:
            raise ErrorNegocio(409, 'PENDIENTE', str(ex)) from ex
        nombre = f"RP_{repo.empresa(conn)['ruc']}.{archivo}"
    return Response(texto(filas).encode('latin-1', errors='replace'), media_type='text/plain; charset=iso-8859-1',
                    headers={'Content-Disposition': f'attachment; filename="{nombre}"'})
