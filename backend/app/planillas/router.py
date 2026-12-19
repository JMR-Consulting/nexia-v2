"""Planillas, bloques P.1 y P.2 (contrato de Planillas v0.1, D-128): parámetros legales, trabajadores y contratos, novedades del mes,
planilla mensual con aportes, renta de 5.ª y provisiones, cierre con asiento (si hay Contabilidad) y boletas."""
from calendar import monthrange
from datetime import date
from decimal import Decimal
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Path, Query
from fastapi.responses import Response
from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

from app.comun.errores import ErrorNegocio
from app.comun.sesion import lectura, token_actual
from app.db import transaccion
from app.planillas import avisos, boletas, calculo, contratos, modalidades, subsidios
from app.planillas import repositorio as repo
from app.plataforma import eventos

router = APIRouter(prefix='/api/planillas', dependencies=[Depends(lectura('planillas.planilla.consultar'))], tags=['planillas'])
UUID_RE = r'^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$'
PERIODO = r'^[0-9]{4}-(0[1-9]|1[0-2])$'
TASA = dict(gt=0, lt=1, max_digits=6, decimal_places=4)
AFP = Literal['HABITAT', 'INTEGRA', 'PRIMA', 'PROFUTURO']
MODALIDAD = Literal['indeterminado', 'inicio_actividad', 'necesidad_mercado', 'reconversion', 'ocasional', 'suplencia', 'emergencia', 'especifico',
                    'intermitente', 'temporada', 'exportacion']
CORREO = Annotated[str, StringConstraints(pattern=r'^[^@\s]+@[^@\s]+\.[a-z]{2,}$', max_length=120, to_lower=True)]
SECTOR = Literal['comercio', 'servicios', 'industria', 'textil', 'agrario', 'construccion', 'pesca', 'mineria', 'transporte', 'otros']
# D-131: regímenes propios de un sector; se ofrecen cuando el sector está en el perfil, y se calculan cuando estén construidos
REGIMEN_SECTOR: dict[str, str] = {}                                  # D-134: agrario y construcción civil ya se calculan


class Estricto(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)


class Parametro(Estricto):
    desde: date
    uit: Decimal = Field(gt=0, max_digits=10, decimal_places=2)
    rmv: Decimal = Field(gt=0, max_digits=10, decimal_places=2)
    essalud: Decimal = Field(**TASA)
    onp: Decimal = Field(**TASA)
    afp_aporte: Decimal = Field(**TASA)
    sis: Decimal = Field(default=Decimal('15.00'), gt=0, max_digits=10, decimal_places=2)   # aporte mensual del empleador al SIS


class TasaAfp(Estricto):
    afp: AFP
    desde: str = Field(pattern=PERIODO)
    comision_flujo: Decimal = Field(ge=0, lt=1, max_digits=6, decimal_places=4)
    prima: Decimal = Field(ge=0, lt=1, max_digits=6, decimal_places=4)
    tope_prima: Decimal = Field(gt=0, max_digits=12, decimal_places=2)


class Trabajador(Estricto):
    tipo_documento: Literal['1', '4', '7', 'A']                             # DNI, carné de extranjería, pasaporte, cédula diplomática
    numero_documento: str = Field(pattern=r'^[0-9A-Z]{8,12}$')
    nombre: str = Field(min_length=3, max_length=150)


class Contrato(Estricto):
    trabajador: Trabajador
    regimen: Literal['general', 'pequena', 'micro', 'construccion', 'agrario']
    cargo: str = Field(min_length=1, max_length=80)
    centro_costo: str = Field(min_length=1, max_length=20)
    pago: Literal['mensual', 'destajo', 'domicilio', 'jornal'] = 'mensual'          # D-130: a destajo (taller) o trabajo a domicilio, con remuneración 0
    remuneracion: Decimal = Field(ge=0, max_digits=12, decimal_places=2)
    asignacion_familiar: bool = False
    pension: Literal['ONP', 'AFP']
    afp: AFP | None = None
    comision: Literal['flujo', 'mixta'] | None = None
    cuspp: str | None = Field(default=None, pattern=r'^[0-9A-Z]{12}$')
    salud: Literal['essalud', 'sis', 'eps'] = 'essalud'      # D-139: EPS, con bonificación de 6.75 %
    ingreso: date
    # D-131: modalidad del contrato (TUO del D. Leg. 728), plazo, causa objetiva y condiciones para el documento
    modalidad: MODALIDAD = 'indeterminado'
    fin: date | None = None
    causa: str | None = Field(default=None, min_length=20, max_length=2000)
    funciones: str | None = Field(default=None, min_length=5, max_length=2000)
    horas_semana: Decimal = Field(default=Decimal('48'), gt=0, le=48, max_digits=4, decimal_places=1)
    prueba_meses: Literal[3, 6, 12] = 3
    domicilio: str | None = Field(default=None, min_length=5, max_length=200)
    # D-133: obrero de construcción civil, por categoría y obra; su jornal sale de la tabla del convenio
    categoria: Literal['operario', 'oficial', 'peon'] | None = None
    # D-142: especialidad del operario para la bonificación por alta especialización (BAE)
    especialidad: Literal['equipo_mediano', 'equipo_pesado', 'electromecanico', 'soldador_6g', 'topografo'] | None = None
    # D-221: hijos en edad escolar con derecho a la asignación por escolaridad del obrero de construcción civil
    hijos_escolares: int = Field(default=0, ge=0, le=20)
    obra: str | None = Field(default=None, pattern=r'^[A-Z0-9_-]{1,20}$')
    # D-134: el régimen agrario es del personal operativo; gratificación y CTS prorrateadas salvo que el trabajador elija sus oportunidades
    area: Literal['operativa', 'administrativa', 'soporte'] = 'operativa'
    prorratea: bool = True
    # D-136: entidad y cuenta donde el trabajador eligió recibir su CTS
    cts_entidad: str | None = Field(default=None, min_length=2, max_length=60)
    cts_cuenta: str | None = Field(default=None, pattern=r'^[0-9-]{6,30}$')

    @model_validator(mode='after')
    def agrario_coherente(self):
        if self.regimen == 'agrario' and self.area != 'operativa':
            raise ValueError('el personal administrativo y de soporte técnico no está comprendido en el régimen agrario (Ley 31110, art. 2)')
        if self.regimen == 'agrario' and self.pago != 'mensual':
            raise ValueError('el régimen agrario se paga con remuneración básica mensual')
        if self.regimen != 'agrario' and not self.prorratea:
            raise ValueError('solo el régimen agrario prorratea o no la gratificación y la CTS')
        return self

    @model_validator(mode='after')
    def construccion_coherente(self):
        cc = self.regimen == 'construccion'
        if cc != (self.categoria is not None) or cc != (self.obra is not None) or cc != (self.pago == 'jornal'):
            raise ValueError('el obrero de construcción civil lleva su categoría, su obra y pago por jornal; los demás contratos, ninguno')
        if self.especialidad and self.categoria != 'operario':
            raise ValueError('la especialidad (BAE) es solo del operario de construcción civil')
        if self.hijos_escolares and not cc:
            raise ValueError('la asignación por escolaridad (hijos_escolares) es del obrero de construcción civil')
        return self

    @model_validator(mode='after')
    def modalidad_coherente(self):
        if self.modalidad == 'indeterminado' and (self.fin or self.causa):
            raise ValueError('el contrato a plazo indeterminado no lleva fecha de fin ni causa objetiva')
        if self.modalidad != 'indeterminado' and not self.causa:
            raise ValueError('el contrato sujeto a modalidad lleva su causa objetiva (art. 72)')
        if (self.modalidad in ('indeterminado', 'intermitente')) != (self.fin is None):
            raise ValueError('el contrato sujeto a modalidad lleva su fecha de fin (salvo el intermitente)')
        if self.fin and self.fin < self.ingreso:
            raise ValueError('la fecha de fin no puede ser anterior al ingreso')
        return self

    @model_validator(mode='after')
    def pension_coherente(self):
        if (self.pension == 'AFP') != (self.afp is not None and self.comision is not None):
            raise ValueError('el afiliado a AFP lleva su AFP y su tipo de comisión; el de ONP, ninguno')
        if (self.pago == 'mensual') != (self.remuneracion > 0):
            raise ValueError('el contrato mensual lleva su remuneración; el de destajo o a domicilio, 0: su remuneración es el destajo del mes')
        if self.salud == 'sis' and self.regimen != 'micro':
            raise ValueError('el SIS semicontributivo es solo para trabajadores de microempresa')
        if self.trabajador.tipo_documento == '1' and not (len(self.trabajador.numero_documento) == 8 and self.trabajador.numero_documento.isdigit()):
            raise ValueError('el DNI tiene 8 dígitos')
        return self


class Perfil(Estricto):
    sectores: list[SECTOR] = Field(min_length=1, max_length=5)
    remype: Literal['micro', 'pequena'] | None = None
    remype_desde: date | None = None
    dias_alerta: int = Field(default=30, ge=1, le=120)
    agraria_grande: bool = False                                          # D-134: 100 o más trabajadores o ventas sobre 1,700 UIT: EsSalud general
    correos_avisos: list[CORREO] = Field(default=[], max_length=5)        # D-132: reciben el correo diario de avisos

    @model_validator(mode='after')
    def coherente(self):
        if (self.remype is None) != (self.remype_desde is None):
            raise ValueError('la condición REMYPE va con su fecha de acreditación')
        if len(set(self.sectores)) < len(self.sectores):
            raise ValueError('cada sector va una sola vez')
        return self


class Prorroga(Estricto):
    hasta: date
    causa: str = Field(min_length=20, max_length=2000)


class Registro(Estricto):
    fecha: date
    prorroga: int | None = Field(default=None, ge=1)


class Cese(Estricto):
    fecha: date
    motivo: str | None = Field(default=None, pattern=r'^(0[1-9]|1[0-9]|20|99)$')   # D-175: motivo de fin del vínculo, tabla 17 del T-Registro


class Novedad(Estricto):
    contrato_id: str = Field(pattern=UUID_RE)
    faltas: Decimal = Field(default=Decimal('0'), ge=0, le=30, max_digits=5, decimal_places=2)
    tardanza: int = Field(default=0, ge=0, le=20_000)
    horas_25: Decimal = Field(default=Decimal('0'), ge=0, le=200, max_digits=6, decimal_places=2)
    horas_35: Decimal = Field(default=Decimal('0'), ge=0, le=200, max_digits=6, decimal_places=2)
    otros_ingresos: Decimal = Field(default=Decimal('0'), ge=0, max_digits=12, decimal_places=2)
    adelantos: Decimal = Field(default=Decimal('0'), ge=0, max_digits=12, decimal_places=2)
    vacaciones: int = Field(default=0, ge=0, le=30)                    # D-140: días de descanso vacacional en el mes


class Novedades(Estricto):
    novedades: list[Novedad] = Field(max_length=2000)

    @model_validator(mode='after')
    def sin_repetir(self):
        if len({n.contrato_id for n in self.novedades}) < len(self.novedades):
            raise ValueError('cada contrato va una sola vez')
        return self


class Cierre(Estricto):
    periodo: str = Field(pattern=PERIODO)


def _modulo(conn) -> None:
    if not eventos.habilitado(conn, 'planillas', date.today().isoformat()):
        raise ErrorNegocio(403, 'MODULO', 'la empresa no tiene contratado el módulo Planillas')


def _limites(periodo: str) -> tuple[str, str]:
    a, m = int(periodo[:4]), int(periodo[5:])
    return f'{periodo}-01', date(a, m, monthrange(a, m)[1]).isoformat()


@router.get('/parametros')
def ver_parametros(token: str = Depends(token_actual)):
    """Valores legales por vigencia y tasas de las AFP por mes de devengue."""
    with transaccion(token) as conn:
        return {'parametros': repo.parametros(conn), 'afp': repo.tasas_afp(conn)}


@router.post('/parametros', status_code=201)
def crear_parametro(d: Parametro, token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        repo.exigir_permiso(conn, 'planillas.trabajador.administrar')
        _modulo(conn)
        repo.crear_parametro(conn, {**d.model_dump(), 'desde': d.desde.isoformat()})
        return {'parametros': repo.parametros(conn), 'afp': repo.tasas_afp(conn)}


@router.post('/afp', status_code=201)
def crear_tasa_afp(d: TasaAfp, token: str = Depends(token_actual)):
    """Tasas de una AFP desde un mes de devengue (las publica la SBS cada mes)."""
    with transaccion(token) as conn:
        repo.exigir_permiso(conn, 'planillas.trabajador.administrar')
        _modulo(conn)
        repo.crear_afp(conn, d.model_dump())
        return {'parametros': repo.parametros(conn), 'afp': repo.tasas_afp(conn)}


@router.get('/contratos')
def listar_contratos(token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        return repo.contratos(conn)


@router.post('/contratos', status_code=201)
def crear_contrato(d: Contrato, token: str = Depends(token_actual)):
    """Contrato del trabajador. Si el documento ya está entre los terceros se usa ese tercero y se marca como trabajador."""
    with transaccion(token) as conn:
        repo.exigir_permiso(conn, 'planillas.trabajador.administrar')
        _modulo(conn)
        centro = repo.centro_id(conn, d.centro_costo)
        if centro is None:
            raise ErrorNegocio(422, 'DATOS', f'el centro de costo {d.centro_costo} no existe')
        obra_id = _validar_regimen(conn, d)
        _validar_plazo(d.modalidad, d.ingreso, d.fin)
        t = repo.trabajador(conn, d.trabajador.tipo_documento, d.trabajador.numero_documento)
        if t is None:
            tid = repo.crear_trabajador(conn, d.trabajador.tipo_documento, d.trabajador.numero_documento, d.trabajador.nombre)
        else:
            tid = t['id']
            if not t['es_trabajador']:
                repo.marcar_trabajador(conn, tid)
        x = d.model_dump(exclude={'trabajador', 'centro_costo', 'obra'})
        return repo.contrato(conn, repo.crear_contrato(conn, {**x, 'obra_id': obra_id, 'ingreso': d.ingreso.isoformat(), 'fin': d.fin.isoformat() if d.fin else None,
                                                              'jornada': 'parcial' if d.horas_semana < 24 else 'completa', 'trabajador_id': tid, 'centro_id': centro}))


# ---- D-131: perfil laboral de la empresa y contratos de trabajo ----
def _regimenes(perfil: dict | None) -> list[str]:
    """Regímenes que la empresa puede usar en sus contratos: el general siempre; el de la MYPE solo con su REMYPE."""
    return (['general'] + ([perfil['remype']] if perfil and perfil['remype'] else [])
            + (['construccion'] if perfil and 'construccion' in perfil['sectores'] else [])
            + (['agrario'] if perfil and 'agrario' in perfil['sectores'] else []))


def _validar_regimen(conn, d: Contrato) -> str | None:
    """Valida el régimen contra el perfil laboral; para construcción civil devuelve la obra."""
    if d.regimen == 'general':
        return None
    if d.regimen == 'agrario':
        p = repo.perfil(conn)
        if p is None or 'agrario' not in p['sectores']:
            raise ErrorNegocio(409, 'SIN_SECTOR', 'el régimen agrario requiere el sector agrario y agroindustrial en el perfil laboral')
        par = repo.parametro_vigente(conn, d.ingreso.isoformat())
        if par and d.remuneracion < par['rmv']:
            raise ErrorNegocio(422, 'DATOS', f"la remuneración básica agraria no puede ser menor a la RMV (S/ {par['rmv']:,.2f})")
        return None
    if d.regimen == 'construccion':
        p = repo.perfil(conn)
        if p is None or 'construccion' not in p['sectores']:
            raise ErrorNegocio(409, 'SIN_SECTOR', 'el régimen de construcción civil requiere el sector construcción en el perfil laboral')
        o = repo.obra_por_codigo(conn, d.obra)
        if o is None:
            raise ErrorNegocio(404, 'NO_EXISTE', f'obra {d.obra} inexistente')
        return o['id']
    p = repo.perfil(conn)
    if p is None or not p['remype']:
        raise ErrorNegocio(409, 'SIN_REMYPE', 'registre en el perfil laboral la acreditación de la empresa en el REMYPE para contratar en el régimen de la MYPE')
    if p['remype'] != d.regimen:
        raise ErrorNegocio(422, 'DATOS', f"la empresa está acreditada en el REMYPE como {'microempresa' if p['remype'] == 'micro' else 'pequeña empresa'}")
    if d.ingreso < p['remype_desde']:
        raise ErrorNegocio(422, 'DATOS', f"ingresó antes de la acreditación en el REMYPE ({p['remype_desde']}): va en el régimen general")


def _validar_plazo(modalidad: str, desde: date, hasta: date | None) -> None:
    tope = modalidades.limite(modalidad, desde)
    if hasta and tope and hasta > tope:
        raise ErrorNegocio(422, 'DATOS', f'el contrato {modalidades.NOMBRES[modalidad]} dura como máximo {modalidades.MAXIMO_MESES[modalidad]} meses: hasta el {tope}')


@router.get('/perfil')
def ver_perfil(token: str = Depends(token_actual)):
    """Perfil laboral de la empresa (sectores, REMYPE, avisos; el domicilio y el representante están en los datos de la empresa, D-202) y los regímenes que puede usar en sus contratos."""
    with transaccion(token) as conn:
        p = repo.perfil(conn)
        return {'perfil': p, 'regimenes': _regimenes(p), 'pendientes': [REGIMEN_SECTOR[x] for x in (p['sectores'] if p else []) if x in REGIMEN_SECTOR]}


@router.put('/perfil')
def fijar_perfil(d: Perfil, token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        repo.exigir_permiso(conn, 'planillas.trabajador.administrar')
        _modulo(conn)
        repo.fijar_perfil(conn, {**d.model_dump(), 'remype_desde': d.remype_desde.isoformat() if d.remype_desde else None})
        p = repo.perfil(conn)
        return {'perfil': p, 'regimenes': _regimenes(p), 'pendientes': [REGIMEN_SECTOR[x] for x in p['sectores'] if x in REGIMEN_SECTOR]}


def _contrato_vigente(conn, contrato_id: str) -> dict:
    k = repo.contrato(conn, contrato_id)
    if k is None:
        raise ErrorNegocio(404, 'NO_EXISTE', 'contrato inexistente')
    return k


@router.post('/contratos/{contrato_id}/prorrogas', status_code=201)
def prorrogar(d: Prorroga, contrato_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    """Prórroga del contrato sujeto a modalidad: empieza el día siguiente a su vencimiento y respeta el plazo máximo de la modalidad."""
    with transaccion(token) as conn:
        repo.exigir_permiso(conn, 'planillas.trabajador.administrar')
        _modulo(conn)
        k = _contrato_vigente(conn, contrato_id)
        if k['modalidad'] in ('indeterminado', 'intermitente'):
            raise ErrorNegocio(422, 'DATOS', f"el contrato {modalidades.NOMBRES[k['modalidad']]} no tiene plazo que prorrogar")
        if k['cese'] is not None:
            raise ErrorNegocio(409, 'ESTADO', f"el contrato cesó el {k['cese']}")
        desde = date.fromordinal(k['vence'].toordinal() + 1)
        if d.hasta < desde:
            raise ErrorNegocio(422, 'DATOS', f"el contrato vence el {k['vence']}: la prórroga va del {desde} en adelante")
        _validar_plazo(k['modalidad'], k['ingreso'], d.hasta)
        repo.crear_prorroga(conn, contrato_id, desde.isoformat(), d.hasta.isoformat(), d.causa)
        return {**repo.contrato(conn, contrato_id), 'detalle_prorrogas': repo.prorrogas(conn, contrato_id)}


@router.put('/contratos/{contrato_id}/registro')
def registrar_presentacion(d: Registro, contrato_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    """Fecha en que el contrato (o su prórroga) se presentó a la Autoridad Administrativa de Trabajo."""
    with transaccion(token) as conn:
        repo.exigir_permiso(conn, 'planillas.trabajador.administrar')
        _modulo(conn)
        k = _contrato_vigente(conn, contrato_id)
        if k['modalidad'] == 'indeterminado':
            raise ErrorNegocio(422, 'DATOS', 'el contrato a plazo indeterminado no se presenta a la Autoridad de Trabajo')
        if d.fecha < k['ingreso']:
            raise ErrorNegocio(422, 'DATOS', f"la presentación no puede ser anterior al contrato ({k['ingreso']})")
        if not repo.registrar_aat(conn, contrato_id, d.prorroga, d.fecha.isoformat()):
            raise ErrorNegocio(404, 'NO_EXISTE', f'el contrato no tiene la prórroga {d.prorroga}')
        return {**repo.contrato(conn, contrato_id), 'detalle_prorrogas': repo.prorrogas(conn, contrato_id)}


@router.get('/contratos/{contrato_id}/documento')
def documento_contrato(contrato_id: str = Path(pattern=UUID_RE), prorroga: int | None = Query(default=None, ge=1), token: str = Depends(token_actual)):
    """El contrato (o su prórroga) en Word, con los datos de la empresa y del trabajador, para revisarlo y firmarlo."""
    with transaccion(token) as conn:
        k = _contrato_vigente(conn, contrato_id)
        p = repo.empleador(conn)
        if p is None:
            raise ErrorNegocio(409, 'SIN_PERFIL', 'registre el domicilio y el representante legal en Configuración › Datos de la empresa para armar el contrato')
        empresa = repo.empresa(conn)
        if prorroga is None:
            contenido, nombre = contratos.contrato(empresa, p, k), f"contrato-{k['numero_documento']}.docx"
        else:
            x = next((r for r in repo.prorrogas(conn, contrato_id) if r['numero'] == prorroga), None)
            if x is None:
                raise ErrorNegocio(404, 'NO_EXISTE', f'el contrato no tiene la prórroga {prorroga}')
            contenido, nombre = contratos.prorroga(empresa, p, k, x), f"prorroga-{prorroga}-{k['numero_documento']}.docx"
    return Response(contenido, media_type='application/vnd.openxmlformats-officedocument.wordprocessingml.document',
                    headers={'Content-Disposition': f'attachment; filename="{nombre}"', 'Cache-Control': 'no-store'})


@router.get('/alertas')
def alertas(fecha: date | None = None, token: str = Depends(token_actual)):
    """Contratos que vencen dentro de los días de aviso del perfil (30 por omisión), vencidos sin cese ni prórroga, sin presentar a la
    Autoridad de Trabajo, al final de su periodo de prueba o por encima del tope de cinco años de contratos sujetos a modalidad."""
    hoy = fecha or date.today()
    with transaccion(token) as conn:
        dias, lista = avisos.calcular(conn, hoy)
        return {'fecha': hoy, 'dias_alerta': dias, 'alertas': lista}


@router.put('/contratos/{contrato_id}/cese')
def cesar_contrato(d: Cese, contrato_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        repo.exigir_permiso(conn, 'planillas.trabajador.administrar')
        _modulo(conn)
        k = repo.contrato(conn, contrato_id)
        if k is None:
            raise ErrorNegocio(404, 'NO_EXISTE', 'contrato inexistente')
        if k['cese'] is not None:
            raise ErrorNegocio(409, 'ESTADO', f"el contrato ya cesó el {k['cese']}")
        if d.fecha < k['ingreso']:
            raise ErrorNegocio(422, 'DATOS', f"el cese no puede ser antes del ingreso ({k['ingreso']})")
        ultima = repo.ultima_cerrada(conn)
        if ultima and d.fecha.isoformat()[:7] <= ultima:
            raise ErrorNegocio(409, 'CERRADA', f'la planilla de {ultima} ya está cerrada: el cese va en un mes posterior')
        repo.cesar(conn, contrato_id, d.fecha.isoformat(), d.motivo)
        return repo.contrato(conn, contrato_id)


@router.get('/novedades/{periodo}')
def ver_novedades(periodo: str = Path(pattern=PERIODO), token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        return list(repo.novedades(conn, periodo).values())


@router.put('/novedades/{periodo}')
def guardar_novedades(d: Novedades, periodo: str = Path(pattern=PERIODO), token: str = Depends(token_actual)):
    """Reemplaza las novedades del mes (faltas, tardanzas, horas extra, otros ingresos y adelantos) mientras la planilla esté abierta."""
    with transaccion(token) as conn:
        repo.exigir_permiso(conn, 'planillas.planilla.cerrar')
        _modulo(conn)
        if repo.planilla_del_periodo(conn, periodo):
            raise ErrorNegocio(409, 'CERRADA', f'la planilla de {periodo} ya está cerrada')
        desde, hasta = _limites(periodo)
        vigentes = {k['id'] for k in repo.contratos_del_mes(conn, desde, hasta)}
        for n in d.novedades:
            if n.contrato_id not in vigentes:
                raise ErrorNegocio(422, 'DATOS', f'el contrato {n.contrato_id} no está vigente en {periodo}')
        repo.guardar_novedades(conn, periodo, [n.model_dump() for n in d.novedades])
        return list(repo.novedades(conn, periodo).values())


CERO = {'faltas': Decimal('0'), 'tardanza': 0, 'horas_25': Decimal('0'), 'horas_35': Decimal('0'), 'otros_ingresos': Decimal('0'), 'adelantos': Decimal('0'),
        'vacaciones': 0}
TOTALES = ('afecta', 'onp', 'afp_aporte', 'afp_prima', 'afp_comision', 'renta5', 'adelantos', 'destajo', 'defectos', 'a_cuenta', 'por_retener', 'beta', 'grati_pagada',
           'cts_pagada', 'neto', 'essalud', 'sis', 'gratificacion', 'bonificacion', 'cts', 'vacaciones', 'vacaciones_gozadas', 'credito_eps',
           'subsidio')


def descansos_del_mes(conn, periodo: str) -> dict[str, dict]:
    """D-188: por contrato, días del mes pagados por el empleador y subsidiados (enfermedad, maternidad), y el inicio del primer descanso."""
    desde, hasta = _limites(periodo)
    por: dict[str, list[dict]] = {}
    for d in repo.descansos(conn, f'{periodo[:4]}-01-01', hasta):
        por.setdefault(d['contrato_id'], []).append(d)
    ini, fin = date.fromisoformat(desde), date.fromisoformat(hasta)
    salida = {}
    for k, v in por.items():
        x = subsidios.dias_mes(v, ini, fin)
        if any(x.values()):
            salida[k] = {**x, 'inicio': min(d['desde'] for d in v if d['hasta'] >= ini)}
    return salida


def _subsidio(conn, periodo: str, k: dict, x: dict | None, rmv: Decimal) -> dict:
    if not x:
        return {}
    v = {c: x[c] for c in ('dias_incapacidad', 'dias_enfermedad', 'dias_maternidad')}
    if x['dias_enfermedad'] + x['dias_maternidad']:
        mensual = k['remuneracion'] + (rmv * Decimal('0.10') if k['asignacion_familiar'] else Decimal('0'))
        inicio = x['inicio'].isoformat()[:7]
        # D-188 (P-95, Pablo 07/12): sin los aportes que exige la Ley 26790 no hay subsidio; los días siguen sin remuneración
        derecho = subsidios.con_derecho(inicio, repo.meses_aportados(conn, k['id'], subsidios.mes_anterior(inicio, 6), subsidios.mes_anterior(inicio, 1)),
                                        repo.primera_cerrada(conn), k['ingreso'])
        v['subsidio_diario'] = subsidios.diario(repo.remuneraciones_previas(conn, k['id'], inicio), mensual) if derecho else Decimal('0')
    return v


def _calcular(conn, periodo: str) -> list[dict]:
    _modulo(conn)
    desde, hasta = _limites(periodo)
    p = repo.parametro_vigente(conn, hasta)
    if p is None:
        raise ErrorNegocio(409, 'SIN_PARAMETROS', f'no hay parámetros de planilla vigentes en {periodo} (UIT, RMV y tasas)')
    nov, anual = repo.novedades(conn, periodo), repo.acumulado_anual(conn, periodo[:4], periodo)
    descansos = descansos_del_mes(conn, periodo)
    destajo = repo.destajo_del_mes(conn, periodo)
    perfil = repo.perfil(conn)
    lineas = []
    for k in repo.contratos_del_mes(conn, desde, hasta):
        if k['pago'] == 'domicilio':
            raise ErrorNegocio(409, 'PENDIENTE', f"{k['nombre']} trabaja a domicilio: su cálculo espera los porcentajes de sus beneficios (P-72)")
        if k['pago'] == 'destajo':
            v = destajo.get(k['id'], {'remuneracion': Decimal('0.00'), 'defectos': Decimal('0.00')})
            k = {**k, 'destajo': v['remuneracion'], 'defectos': v['defectos']}
        if k['regimen'] == 'agrario':
            k = {**k, 'agraria_grande': bool(perfil and perfil['agraria_grande'])}
        afp = repo.afp_vigente(conn, k['afp'], periodo) if k['pension'] == 'AFP' else None
        if k['pension'] == 'AFP' and afp is None:
            raise ErrorNegocio(409, 'SIN_PARAMETROS', f"no hay tasas de {k['afp']} vigentes en {periodo}")
        a = anual.get(k['trabajador_id'], {'afecta': Decimal('0'), 'renta5': Decimal('0')})
        n = {**nov.get(k['id'], CERO), **_subsidio(conn, periodo, k, descansos.get(k['id']), p['rmv'])}
        x = calculo.linea(periodo, k, n, p, afp, a)
        lineas.append({'contrato_id': k['id'], 'numero_documento': k['numero_documento'], 'nombre': k['nombre'], 'cargo': k['cargo'], 'regimen': k['regimen'],
                       'centro_costo': k['centro_costo'], 'pension': k['pension'], 'afp': k['afp'], **x})
    return lineas


def _resumen(periodo: str, lineas: list[dict], extra: dict | None = None) -> dict:
    return {**(extra or {}), 'periodo': periodo, 'lineas': lineas, 'totales': {c: sum((x[c] for x in lineas), Decimal('0.00')) for c in TOTALES}}


@router.get('/planillas/previa')
def planilla_previa(periodo: str = Query(pattern=PERIODO), token: str = Depends(token_actual)):
    """La planilla del mes calculada con las novedades registradas, sin cerrarla."""
    with transaccion(token) as conn:
        if repo.planilla_del_periodo(conn, periodo):
            raise ErrorNegocio(409, 'CERRADA', f'la planilla de {periodo} ya está cerrada')
        return _resumen(periodo, _calcular(conn, periodo))


@router.post('/planillas', status_code=201)
def cerrar_planilla(d: Cierre, token: str = Depends(token_actual)):
    """Cierra la planilla del mes (documento PLA): las planillas van en orden y una por mes. Con Contabilidad genera el asiento de
    remuneraciones, aportes, retenciones, provisiones de gratificación, CTS y vacaciones, y el destino de los centros que lo tengan."""
    with transaccion(token) as conn:
        repo.exigir_permiso(conn, 'planillas.planilla.cerrar')
        _modulo(conn)
        if repo.planilla_del_periodo(conn, d.periodo):
            raise ErrorNegocio(409, 'CERRADA', f'la planilla de {d.periodo} ya está cerrada')
        ultima = repo.ultima_cerrada(conn)
        if ultima and d.periodo < ultima:
            raise ErrorNegocio(409, 'ORDEN', f'ya está cerrada la planilla de {ultima}: no se cierra un mes anterior')
        lineas = _calcular(conn, d.periodo)
        if not lineas:
            raise ErrorNegocio(409, 'SIN_TRABAJADORES', f'no hay contratos vigentes en {d.periodo}')
        _, hasta = _limites(d.periodo)
        doc = repo.crear_planilla(conn, d.periodo, hasta)
        publicadas, destinos, areas, retener, carteras = [], {}, {}, [], []
        for x in lineas:
            repo.registrar_linea(conn, doc, x['contrato_id'], x)
            k = repo.contrato(conn, x['contrato_id'])
            if x['centro_costo'] not in destinos:
                destinos[x['centro_costo']] = repo.centro_destino(conn, x['centro_costo'])
                areas[x['centro_costo']] = repo.centro_area(conn, x['centro_costo'])
            # D-193: la remuneración, EsSalud y la CTS van a la cuenta de su área (621101/621102/621103, 627101/627102, 629101/629102)
            area = areas[x['centro_costo']]
            rem = x['afecta'] - x['grati_pagada'] - x['vacaciones_gozadas']
            cero = Decimal('0.00')
            # la remuneración vacacional del mes ya es costo: se reconoció en la provisión de vacaciones de cada mes (D-140)
            costo = (x['afecta'] - x['vacaciones_gozadas'] + x['cts_pagada'] + x['beta'] + x['essalud'] + x['sis'] + x['gratificacion'] + x['bonificacion'] + x['cts']
                     + x['vacaciones'])
            f = lambda v: format(v, 'f')
            publicadas.append({'cc': x['centro_costo'], 'anexo': k['trabajador_id'],
                               'remuneracion': f(rem if area not in ('ventas', 'produccion') else cero), 'remuneracion_ventas': f(rem if area == 'ventas' else cero),
                               'remuneracion_planta': f(rem if area == 'produccion' else cero),
                               'essalud_adm': f(x['essalud'] if area != 'produccion' else cero), 'essalud_planta': f(x['essalud'] if area == 'produccion' else cero),
                               'cts_adm': f(x['cts'] if area != 'produccion' else cero), 'cts_planta': f(x['cts'] if area == 'produccion' else cero),
                               'vacaciones_gozadas': f(x['vacaciones_gozadas']),
                               'grati_pagada': f(x['grati_pagada']), 'cts_pagada': f(x['cts_pagada']), 'beta': f(x['beta']), 'essalud': f(x['essalud']), 'sis': f(x['sis']),
                               'credito_eps': f(x['credito_eps']), 'subsidio': f(x['subsidio']),
                               'onp': f(x['onp']), 'afp': f(x['afp_aporte'] + x['afp_prima'] + x['afp_comision']), 'quinta': f(x['renta5']),
                               'adelantos': f(x['adelantos'] + x['a_cuenta']), 'defectos': f(x['defectos']), 'por_retener': f(x['por_retener']),
                               'neto': f(x['neto']), 'gratificacion': f(x['gratificacion'] + x['bonificacion']),
                               'cts': f(x['cts']), 'vacaciones': f(x['vacaciones']), 'destino': f(costo) if destinos[x['centro_costo']] else '0'})
            if x['por_retener'] > 0:
                retener.append({'dni': x['numero_documento'], 'importe': f(x['por_retener'])})
            if x['neto'] > 0:
                carteras.append({'lado': 'pagar', 'clase': 'remuneracion', 'tercero_id': k['trabajador_id'], 'comprobante': f'Planilla {d.periodo}', 'fecha': hasta,
                                 'moneda': 'PEN', 'total': f(x['neto']), 'signo': 1})
        _, r = eventos.publicar(conn, 'planillas.planilla', doc, {'lineas': publicadas, 'retener': retener, 'carteras': carteras,
                                                                   'glosa': f'Planilla de remuneraciones {d.periodo}'}, hasta)
        if retener and 'confeccion' not in r:
            raise ErrorNegocio(409, 'SIN_CONFECCION', 'hay retenciones del destajo por descontar y el módulo Confección no está activo')
        if (r.get('confeccion') or {}).get('sin_operario'):
            raise ErrorNegocio(409, 'SIN_OPERARIO', f"no hay operario a destajo con DNI {r['confeccion']['sin_operario'][0]} para descontarle lo que falta retener")
        if 'contabilidad' in r and r['contabilidad']['asiento_id'] is None:
            raise ErrorNegocio(409, 'SIN_ASIENTO', 'la planilla no genera asiento con la plantilla vigente')
        return _resumen(d.periodo, repo.lineas(conn, doc), {**repo.planilla(conn, doc), 'asiento_id': r.get('contabilidad', {}).get('asiento_id')})


@router.get('/planillas')
def listar_planillas(token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        return repo.planillas(conn)


@router.get('/planillas/{planilla_id}')
def ver_planilla(planilla_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        p = repo.planilla(conn, planilla_id)
        if p is None:
            raise ErrorNegocio(404, 'NO_EXISTE', 'planilla inexistente')
        return _resumen(p['periodo'], repo.lineas(conn, planilla_id), p)


@router.get('/planillas/{planilla_id}/boletas')
def descargar_boletas(planilla_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    """Boletas de pago de la planilla en PDF, una por trabajador."""
    with transaccion(token) as conn:
        p = repo.planilla(conn, planilla_id)
        if p is None:
            raise ErrorNegocio(404, 'NO_EXISTE', 'planilla inexistente')
        pdf = boletas.pdf(repo.empresa(conn), p, repo.lineas(conn, planilla_id))
    return Response(pdf, media_type='application/pdf', headers={'Content-Disposition': f'inline; filename="boletas-{p["periodo"]}.pdf"'})
