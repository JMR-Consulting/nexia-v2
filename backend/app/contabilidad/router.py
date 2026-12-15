"""Contabilidad: plan de cuentas, periodos, asientos manuales, extorno y libros (diario, mayor, balance de comprobación)."""
import re
import uuid
from datetime import date, timedelta
from decimal import Decimal
from typing import Literal

from fastapi import APIRouter, Depends, Header, Path, Query
from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.comun import exportar
from app.comun.errores import ErrorNegocio
from app.comun.exportar import Reporte
from app.comun.sesion import token_actual
from app.contabilidad import repositorio as repo
from app.db import transaccion
from app.plataforma import eventos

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
    cif_fijo: bool = False          # D-119: en un centro CIF, la cuenta es costo indirecto fijo


class CifFijo(Estricto):
    cif_fijo: bool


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


class Cuentas(Estricto):
    cuentas: list[CuentaNueva] = Field(min_length=1, max_length=3000)


@router.post('/cuentas/importacion', status_code=201)
def importar_cuentas(datos: Cuentas, token: str = Depends(token_actual)):
    """D-224: plan de cuentas propio de la empresa, todo o nada. Cada cuenta cuelga de la más larga existente o de la carga que sea su
    prefijo; si una ya existe, se repite o no tiene padre, no entra ninguna."""
    codigos = [c.codigo for c in datos.cuentas]
    repetidas = sorted({c for c in codigos if codigos.count(c) > 1})
    if repetidas:
        raise ErrorNegocio(422, 'DATOS', f"cuentas repetidas en la carga: {', '.join(repetidas)}")
    with transaccion(token) as conn:
        existentes = {c['codigo'] for c in repo.cuentas(conn)}
        ya = sorted(set(codigos) & existentes)
        if ya:
            raise ErrorNegocio(409, 'EXISTE', f"cuentas ya registradas: {', '.join(ya[:20])}")
        todas = existentes | set(codigos)
        for c in sorted(datos.cuentas, key=lambda c: (len(c.codigo), c.codigo)):
            d = c.model_dump()
            d['padre'] = None if len(c.codigo) == 2 else next((c.codigo[:n] for n in range(len(c.codigo) - 1, 1, -1) if c.codigo[:n] in todas), None)
            if len(c.codigo) > 2 and d['padre'] is None:
                raise ErrorNegocio(422, 'DATOS', f'la cuenta {c.codigo} no tiene una cuenta padre registrada ni en la carga')
            repo.crear_cuenta(conn, d)
        return {'registradas': len(datos.cuentas)}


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


class LineaApertura(Estricto):
    cuenta: str = Field(pattern=r'^[0-9]{6}$')
    cargo: Decimal = Field(default=Decimal(0), ge=0, max_digits=16, decimal_places=2)
    abono: Decimal = Field(default=Decimal(0), ge=0, max_digits=16, decimal_places=2)
    documento: str | None = Field(default=None, pattern=r'^[0-9A-Z]{8,15}$')    # RUC o documento del tercero, para las cuentas con anexo
    centro_costo: str | None = Field(default=None, max_length=20)

    @model_validator(mode='after')
    def un_lado(self):
        if (self.cargo > 0) == (self.abono > 0):
            raise ValueError(f'cuenta {self.cuenta}: cada línea lleva cargo o abono, no ambos ni ninguno')
        return self


class Apertura(Estricto):
    fecha: date
    glosa: str = Field(default='Asiento de apertura', min_length=3, max_length=300)
    lineas: list[LineaApertura] = Field(min_length=2, max_length=5000)


@router.post('/apertura', status_code=201)
def registrar_apertura(datos: Apertura, token: str = Depends(token_actual)):
    """D-225: asiento de apertura con los saldos al corte, pegado desde Excel; el anexo se indica con el RUC o el documento del tercero.
    Origen saldo_inicial (el PLE lo marca como apertura). Uno vigente por empresa: para rehacerlo se extorna el anterior."""
    cargos, abonos = sum(x.cargo for x in datos.lineas), sum(x.abono for x in datos.lineas)
    if cargos != abonos:
        raise ErrorNegocio(422, 'DATOS', f'la apertura no cuadra: cargos {cargos} y abonos {abonos}')
    with transaccion(token) as conn:
        if repo.apertura_vigente(conn):
            raise ErrorNegocio(409, 'EXISTE', 'ya hay un asiento de apertura vigente: extórnelo para registrar otro')
        docs = sorted({x.documento for x in datos.lineas if x.documento})
        terceros = repo.terceros_por_documento(conn, docs)
        faltan = [n for n in docs if n not in terceros]
        if faltan:
            raise ErrorNegocio(422, 'DATOS', f"terceros no registrados: {', '.join(faltan[:20])}")
        lineas = []
        for x in datos.lineas:
            ln = {'cuenta': x.cuenta, 'cargo': str(x.cargo), 'abono': str(x.abono), 'moneda': 'PEN'}
            if x.documento:
                ln.update(anexo_tipo='tercero', anexo_id=terceros[x.documento])
            if x.centro_costo:
                ln['cc'] = x.centro_costo
            lineas.append(ln)
        fecha = datos.fecha.isoformat()
        doc = repo.crear_documento_manual(conn, fecha, 'PEN', None)
        if doc is None:
            raise ErrorNegocio(409, 'CONFIGURACION', 'la empresa no tiene el tipo de documento AS (asiento manual) configurado')
        asiento_id = repo.registrar_asiento(conn, f'apertura:{uuid.uuid4()}', doc, fecha, datos.glosa, lineas, 'saldo_inicial')
        repo.declarar_total(conn, doc, cargos)
        repo.confirmar_documento(conn, doc, 'MAN')
        return repo.asiento(conn, asiento_id)


@router.post('/asientos/{asiento_id}/extorno', status_code=201)
def extornar(datos: Extorno, asiento_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        nuevo = repo.extornar(conn, asiento_id, f'extorno:{asiento_id}', datos.fecha.isoformat(), datos.glosa)
        return repo.asiento(conn, nuevo)


FORMATO = Query(default='json', pattern=r'^(json|xlsx|pdf)$')
NIVELES = {2: 'Cuenta', 3: 'Subcuenta (3 dígitos)', 4: 'Divisionaria (4 dígitos)', 5: 'Subdivisionaria (5 dígitos)', 6: 'Cuenta imputable (6 dígitos)'}


def _suma(filas_: list[dict], clave: str):
    return sum((f[clave] for f in filas_), Decimal('0.00'))


def _reporte(conn, titulo: str, archivo: str, detalle: str, columnas, filas_, totales=None, notas=None) -> Reporte:
    e = repo.empresa_actual(conn)
    return Reporte(titulo, archivo, e['razon_social'], e['ruc'], detalle, columnas, filas_, totales or {}, notas or [])


@router.get('/diario')
def libro_diario(periodo: str = Query(pattern=PERIODO_RE), formato: str = FORMATO, token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        filas_ = repo.diario(conn, periodo)
        if formato == 'json':
            return filas_
        r = _reporte(conn, 'Libro diario', f'libro_diario_{periodo}', f'Periodo {periodo} · importes en soles',
                     [('fecha', 'Fecha', 'texto'), ('comprobante', 'Comprobante', 'texto'), ('glosa', 'Glosa', 'texto'), ('cuenta', 'Cuenta', 'texto'),
                      ('nombre', 'Denominación', 'texto'), ('cargo', 'Cargo', 'importe'), ('abono', 'Abono', 'importe')],
                     filas_, {'cargo': _suma(filas_, 'cargo'), 'abono': _suma(filas_, 'abono')})
    return exportar.respuesta(r, formato)


@router.get('/mayor')
def libro_mayor(cuenta: str = Query(pattern=r'^[0-9]{2,6}$'), periodo: str = Query(pattern=PERIODO_RE), formato: str = FORMATO,
                token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        m = repo.mayor(conn, cuenta, periodo)
        if formato == 'json':
            return m
        saldo, filas_ = m['saldo_inicial'], []
        for x in m['movimientos']:
            saldo += x['cargo'] - x['abono']
            filas_.append({**x, 'saldo': saldo})
        inicial = [{'fecha': '', 'comprobante': '', 'glosa': 'Saldo inicial', 'cuenta': cuenta, 'cargo': None, 'abono': None, 'saldo': m['saldo_inicial']}]
        r = _reporte(conn, f'Libro mayor · cuenta {cuenta}', f'libro_mayor_{cuenta}_{periodo}', f'Periodo {periodo} · importes en soles',
                     [('fecha', 'Fecha', 'texto'), ('comprobante', 'Comprobante', 'texto'), ('glosa', 'Glosa', 'texto'), ('cuenta', 'Cuenta', 'texto'),
                      ('cargo', 'Cargo', 'importe'), ('abono', 'Abono', 'importe'), ('saldo', 'Saldo', 'importe')],
                     inicial + filas_, {'cargo': _suma(m['movimientos'], 'cargo'), 'abono': _suma(m['movimientos'], 'abono'), 'saldo': saldo})
    return exportar.respuesta(r, formato)


@router.get('/balance')
def balance_comprobacion(periodo: str = Query(pattern=PERIODO_RE), nivel: int = Query(default=6, ge=2, le=6), formato: str = FORMATO,
                         token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        filas_ = repo.balance(conn, periodo, nivel)
        if formato == 'json':
            return filas_
        cero = Decimal('0.00')
        filas_ = [{**f, 'deudor': max(f['saldo_final'], cero), 'acreedor': max(-f['saldo_final'], cero)} for f in filas_]
        r = _reporte(conn, 'Balance de comprobación', f'balance_comprobacion_{periodo}', f'Periodo {periodo} · nivel: {NIVELES[nivel]} · importes en soles',
                     [('cuenta', 'Cuenta', 'texto'), ('nombre', 'Denominación', 'texto'), ('saldo_inicial', 'Saldo inicial', 'importe'),
                      ('cargos', 'Cargos', 'importe'), ('abonos', 'Abonos', 'importe'), ('deudor', 'Saldo deudor', 'importe'), ('acreedor', 'Saldo acreedor', 'importe')],
                     filas_, {k: _suma(filas_, k) for k in ('saldo_inicial', 'cargos', 'abonos', 'deudor', 'acreedor')})
    return exportar.respuesta(r, formato)


# ---------------------------------------------------------------- Plantillas y documentos por plantilla (v0.10, obs. 382)
EVENTO_CONTABLE_RE = r'^contabilidad\.[a-z_]{3,40}$'
CLAVE_DATO_RE = r'^[a-z_]{1,40}$'
CODIGO_RE = r'^[a-z_]{2,40}$'


class LineaPlantilla(Estricto):
    lado: Literal['cargo', 'abono']
    hecho: Literal['dato', 'kardex', 'costo', 'reclasificacion', 'reexpresion', 'calculo']
    regla_cuenta: Literal['fija', 'rubro_existencia', 'rubro_consumo', 'rubro_compra', 'rubro_variacion', 'centro_costo_destino',
                          'proceso_objeto', 'objeto_variacion', 'cuenta_anterior', 'cuenta_hecho', 'cuenta_dato']
    cuenta_fija: str | None = Field(default=None, pattern=r'^[0-9]{6}$')
    regla_importe: Literal['costo', 'diferencia', 'tc_diferencia', 'dato', 'gastos', 'valor_libros']
    dato: str | None = Field(default=None, pattern=CLAVE_DATO_RE)
    filtro_tipo: list[str] | None = Field(default=None, min_length=1, max_length=10)
    filtro_naturaleza: list[Literal['material', 'mano_obra', 'servicio', 'cif_variable', 'cif_fijo']] | None = Field(default=None, min_length=1)
    filtro_fuente: list[str] | None = Field(default=None, min_length=1, max_length=10)
    filtro_signo: Literal['positivo', 'negativo'] | None = None
    filtro_entre_clases: bool | None = None
    regla_centro_costo: Literal['objeto_costo', 'fijo'] | None = None
    centro_costo_codigo: str | None = Field(default=None, min_length=1, max_length=20)

    @model_validator(mode='after')
    def coherente(self):
        for lista in (self.filtro_tipo or []) + (self.filtro_fuente or []):
            if not re.fullmatch(CODIGO_RE, lista):
                raise ValueError('los filtros son códigos en minúsculas')
        if (self.regla_cuenta == 'fija') != (self.cuenta_fija is not None):
            raise ValueError('cuenta_fija va solo con regla_cuenta fija')
        if (self.regla_centro_costo == 'fijo') != (self.centro_costo_codigo is not None):
            raise ValueError('centro_costo_codigo va solo con regla_centro_costo fijo')
        if self.regla_cuenta == 'cuenta_dato' and (self.hecho != 'dato' or self.dato is None):
            raise ValueError('cuenta_dato toma la cuenta del dato publicado (cuenta_<dato>): va con hecho dato y su dato')
        return self


class PlantillaNueva(Estricto):
    tipo_evento: str = Field(pattern=EVENTO_CONTABLE_RE)
    vigente_desde: date
    lineas: list[LineaPlantilla] = Field(min_length=2, max_length=60)


class DocumentoPlantilla(Estricto):
    tipo_evento: str = Field(pattern=EVENTO_CONTABLE_RE)
    fecha: date
    glosa: str = Field(min_length=3, max_length=300)
    moneda: str = Field(default='PEN', pattern=r'^[A-Z]{3}$')
    tipo_cambio: Decimal | None = Field(default=None, gt=0, max_digits=12, decimal_places=6)
    tercero_id: str | None = Field(default=None, pattern=UUID_RE)
    datos: dict[str, Decimal] = Field(min_length=1, max_length=30)

    @model_validator(mode='after')
    def claves(self):
        for k, v in self.datos.items():
            if not re.fullmatch(CLAVE_DATO_RE, k) or k == 'clave_idempotente':
                raise ValueError(f'clave de dato inválida: {k}')
            if v <= 0 or v.as_tuple().exponent < -6 or abs(v) >= Decimal('1e16'):
                raise ValueError(f'el dato {k} debe ser positivo con hasta 6 decimales')
        return self


@router.get('/plantillas')
def listar_plantillas(token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        return repo.plantillas(conn)


@router.get('/plantillas/{version_id}')
def ver_plantilla(version_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        p = repo.plantilla(conn, version_id)
    if not p:
        raise ErrorNegocio(404, 'NO_EXISTE', 'plantilla inexistente')
    return p


@router.post('/plantillas', status_code=201)
def crear_plantilla(datos: PlantillaNueva, token: str = Depends(token_actual)):
    """Primera versión publicada de la plantilla de un evento contable. Una versión nueva de una plantilla existente queda
    para el versionado con cierre de vigencia (pendiente)."""
    with transaccion(token) as conn:
        if repo.plantilla_existe(conn, datos.tipo_evento):
            raise ErrorNegocio(409, 'EXISTE', 'ya hay una plantilla para ese tipo de evento')
        v = repo.crear_plantilla(conn, datos.tipo_evento, datos.vigente_desde.isoformat(), [x.model_dump() for x in datos.lineas])
        return repo.plantilla(conn, v)


@router.post('/documentos', status_code=201)
def registrar_documento(datos: DocumentoPlantilla, token: str = Depends(token_actual), idempotency_key: str | None = Header(default=None, max_length=80)):
    """Documento contable por plantilla: se registra, se confirma y el motor genera su asiento desde los datos (DSL de la
    plantilla vigente del tipo de evento). La reexpresión de cierre es el evento contabilidad.reexpresion con tc_compra y tc_venta."""
    if datos.moneda != 'PEN' and datos.tipo_cambio is None:
        raise ErrorNegocio(422, 'DATOS', 'un documento en moneda extranjera exige tipo de cambio')
    valores = {k: str(v) for k, v in datos.datos.items()}
    if idempotency_key:
        valores['clave_idempotente'] = idempotency_key
    with transaccion(token) as conn:
        if idempotency_key:
            previo = repo.asiento_por_clave(conn, datos.tipo_evento, idempotency_key)
            if previo:
                return {**repo.asiento(conn, previo), 'avisos': repo.avisos_tercero(conn, datos.tercero_id)}
        if not repo.plantilla_existe(conn, datos.tipo_evento):
            raise ErrorNegocio(404, 'NO_EXISTE', 'no hay plantilla para ese tipo de evento')
        a = repo.documento_por_plantilla(conn, datos.tipo_evento, datos.fecha.isoformat(), datos.moneda, datos.tipo_cambio, datos.tercero_id,
                                         valores, datos.glosa)
        if a is None:
            raise ErrorNegocio(409, 'CONFIGURACION', 'la empresa no tiene el tipo de documento DP (documento contable por plantilla) configurado')
        if a == '':
            raise ErrorNegocio(409, 'SIN_ASIENTO', 'los datos no generan asiento con la plantilla vigente')
        # P-50: con un proveedor o cliente de RUC no activo o no habido se registra, pero la respuesta lleva el aviso
        return {**repo.asiento(conn, a), 'avisos': repo.avisos_tercero(conn, datos.tercero_id)}


# ---- D-119: cuentas de CIF fijo y CIF del periodo para Costos ----
@router.put('/cuentas/{codigo}/cif')
def marcar_cif_fijo(d: CifFijo, codigo: str = Path(pattern=r'^[0-9]{2,6}$'), token: str = Depends(token_actual)):
    """Marca la cuenta como costo indirecto fijo (alquiler, depreciación, sueldos de supervisión); sin marca, el CIF es variable."""
    with transaccion(token) as conn:
        c = repo.marcar_cif_fijo(conn, codigo, d.cif_fijo)
        if c is None:
            raise ErrorNegocio(404, 'NO_EXISTE', 'cuenta inexistente')
        return c


@router.post('/cif', status_code=201)
def llevar_cif(d: PeriodoNuevo, token: str = Depends(token_actual)):
    """Lleva a Costos el CIF del periodo: gastos contabilizados con los centros CIF, fijo y variable. Si ya se llevó, solo lleva el aumento."""
    a, m = int(d.periodo[:4]), int(d.periodo[5:])
    fin = (date(a + (m == 12), m % 12 + 1, 1) - timedelta(days=1)).isoformat()
    hoy = date.today().isoformat()
    fecha = min(fin, hoy) if f'{d.periodo}-01' <= hoy else fin
    with transaccion(token) as conn:
        repo.exigir_permiso_asiento(conn)
        if not eventos.habilitado(conn, 'costos', fecha):
            raise ErrorNegocio(409, 'SIN_COSTOS', 'el módulo Costos no está activo')
        centros = repo.cif_contable(conn, d.periodo)
        lineas, resumen = [], []
        for c in centros:
            objeto = repo.pool(conn, c['centro_id'], c['centro'], c['nombre'], d.periodo)
            ya = repo.acumulado_pool(conn, objeto)
            fila = {'centro': c['centro'], 'fijo': c['fijo'], 'variable': c['variable'], 'llevado_antes': ya.get('cif_fijo', Decimal('0.00')) + ya.get('cif_variable', Decimal('0.00'))}
            for comp, total in (('cif_fijo', c['fijo']), ('cif_variable', c['variable'])):
                delta = total - ya.get(comp, Decimal('0'))
                if delta < 0:
                    raise ErrorNegocio(409, 'CIF_MENOR', f"el {comp.replace('_', ' ')} del centro {c['centro']} bajó a {total} después de llevarse a Costos: revise los asientos del periodo")
                if delta > 0:
                    lineas.append({'linea': len(lineas) + 1, 'objeto_id': objeto, 'fuente': 'cif', 'componente': comp, 'importe': str(delta)})
            resumen.append(fila)
        if not lineas:
            raise ErrorNegocio(409, 'SIN_CAMBIOS', f'no hay CIF nuevo del periodo {d.periodo}: los gastos de los centros CIF ya se llevaron a Costos o no hay')
        doc, registro = repo.crear_documento_cif(conn, fecha)
        eventos.publicar(conn, 'contabilidad.cif', doc, {'costos': lineas, 'glosa': f'CIF del periodo {d.periodo}'}, fecha, solo=('costos',))
        return {'registro': registro, 'periodo': d.periodo, 'centros': resumen, 'llevado': sum((Decimal(x['importe']) for x in lineas), Decimal('0.00'))}

