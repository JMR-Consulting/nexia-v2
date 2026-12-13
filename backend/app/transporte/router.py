"""NEXIA Transporte T.1 (D-207): unidades de la flota, viajes con su objeto de costo y liquidación mensual del costo por kilómetro.

El viaje (VTR) nace en ruta con el odómetro de salida y su objeto de costo, al que Compras y Almacén cargan lo directo; se cierra con la
llegada y el odómetro, y su recorrido va por evento a Activo fijo como lectura de uso de la unidad. La liquidación del mes (LTR) reparte el
pool de CIF del centro de cada unidad (depreciación, seguros, mantenimiento) entre sus viajes cerrados del mes por kilómetro; la unidad
sin recorrido deja su CIF como gasto del periodo. El asiento de destino (693211 costo del servicio absorbido, D-212; 925101 no absorbido;
contra 791101) sale del libro de costos, como la distribución del CIF de Costos (D-124)."""
import calendar
from datetime import date
from decimal import Decimal
from typing import Literal

from fastapi import APIRouter, Depends, Path, Query
from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.comun.errores import ErrorNegocio
from app.comun.sesion import token_actual
from app.db import transaccion
from app.plataforma import eventos
from app.transporte import repositorio as repo

router = APIRouter(prefix='/api/transporte', tags=['transporte'])
UUID_RE = r'^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$'
PERIODO_RE = r'^[0-9]{4}-(0[1-9]|1[0-2])$'
UNIDAD, VIAJE = 'transporte.unidad.administrar', 'transporte.viaje.registrar'
KM = Decimal('0.1')


def _abrir(conn, fecha: str, permiso: str | None) -> None:
    if not eventos.habilitado(conn, 'transporte', fecha):
        raise ErrorNegocio(403, 'MODULO', 'la empresa no tiene contratado el módulo Transporte')
    if permiso:
        repo.exigir_permiso(conn, permiso)


def _existe(x, que: str):
    if x is None:
        raise ErrorNegocio(404, 'NO_EXISTE', f'{que} inexistente')
    return x


# ---- unidades de la flota ----
class Unidad(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)
    tipo: Literal['tracto', 'camion', 'furgon', 'semirremolque', 'camioneta', 'otro']
    descripcion: str = Field(min_length=2, max_length=120)
    capacidad_t: Decimal | None = Field(default=None, gt=0, max_digits=8, decimal_places=2)
    centro_costo: str = Field(pattern=r'^[A-Z0-9_]{1,12}$')


class UnidadNueva(Unidad):
    placa: str = Field(pattern=r'^[A-Z0-9-]{3,10}$')
    odometro: Decimal = Field(ge=0, max_digits=12, decimal_places=1)


class UnidadCambio(Unidad):
    activa: bool = True


def _centro(conn, codigo: str, salvo: str | None) -> str:
    c = repo.centro(conn, codigo)
    if c is None:
        raise ErrorNegocio(422, 'DATOS', f'el centro de costo {codigo} no existe')
    if not c['cif']:
        raise ErrorNegocio(422, 'DATOS', f'el centro de costo {codigo} no es de costos indirectos (CIF): márquelo como CIF para que su depreciación, '
                                         'seguros y mantenimiento lleguen al costo por kilómetro')
    otra = repo.centro_usado(conn, c['id'], salvo)
    if otra:
        raise ErrorNegocio(409, 'EXISTE', f'el centro de costo {codigo} ya es de la unidad {otra}: cada unidad lleva su propio centro')
    return c['id']


@router.get('/unidades')
def listar_unidades(token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        _abrir(conn, date.today().isoformat(), None)
        return repo.unidades(conn)


@router.post('/unidades', status_code=201)
def crear_unidad(d: UnidadNueva, token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        _abrir(conn, date.today().isoformat(), UNIDAD)
        if repo.placa_usada(conn, d.placa):
            raise ErrorNegocio(409, 'EXISTE', f'ya existe la unidad de placa {d.placa}')
        centro_id = _centro(conn, d.centro_costo, None)
        return repo.unidad(conn, repo.crear_unidad(conn, {**d.model_dump(exclude={'centro_costo'}), 'centro_id': centro_id}))


@router.put('/unidades/{unidad_id}')
def cambiar_unidad(d: UnidadCambio, unidad_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        _abrir(conn, date.today().isoformat(), UNIDAD)
        u = _existe(repo.unidad(conn, unidad_id), 'unidad')
        if not d.activa and repo.en_ruta(conn, unidad_id):
            raise ErrorNegocio(409, 'ESTADO', f"la unidad {u['placa']} tiene en ruta el viaje {repo.en_ruta(conn, unidad_id)}: ciérrelo antes de darla de baja")
        centro_id = _centro(conn, d.centro_costo, unidad_id)
        repo.cambiar_unidad(conn, unidad_id, {**d.model_dump(exclude={'centro_costo'}), 'centro_id': centro_id})
        return repo.unidad(conn, unidad_id)


# ---- viajes ----
class ViajeNuevo(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)
    unidad_id: str = Field(pattern=UUID_RE)
    cliente_documento: str | None = Field(default=None, pattern=r'^[0-9]{8}$|^[0-9]{11}$')
    conductor: str = Field(min_length=3, max_length=120)
    origen: str = Field(min_length=2, max_length=80)
    destino: str = Field(min_length=2, max_length=80)
    carga: str | None = Field(default=None, min_length=2, max_length=120)
    toneladas: Decimal | None = Field(default=None, gt=0, max_digits=8, decimal_places=2)
    flete: Decimal | None = Field(default=None, ge=0, max_digits=14, decimal_places=2)   # sin flete: el de la tarifa vigente (D-211)
    salida: date
    odometro_salida: Decimal = Field(ge=0, max_digits=12, decimal_places=1)

    @model_validator(mode='after')
    def _carga(self):
        if self.toneladas is not None and self.carga is None:
            raise ValueError('las toneladas van con la descripción de la carga')
        return self


class Cierre(BaseModel):
    model_config = ConfigDict(extra='forbid')
    llegada: date
    odometro_llegada: Decimal = Field(gt=0, max_digits=12, decimal_places=1)


def _viaje(v: dict) -> dict:
    total = v['costo_directo'] + v['costo_unidad']
    km = v['km']
    return {**v, 'costo_total': total, 'margen': (v['flete'] - total).quantize(Decimal('0.01')),
            'margen_facturado': (v['facturado'] - total).quantize(Decimal('0.01')) if v['facturado'] else None,   # D-215
            'costo_km': (total / km).quantize(Decimal('0.0001')) if km else None,
            'costo_tkm': (total / (km * v['toneladas'])).quantize(Decimal('0.0001')) if km and v['toneladas'] else None}


@router.get('/viajes')
def listar_viajes(estado: Literal['en_ruta', 'cerrado', 'anulado'] | None = None, periodo: str | None = Query(default=None, pattern=PERIODO_RE),
                  unidad_id: str | None = Query(default=None, pattern=UUID_RE), token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        _abrir(conn, date.today().isoformat(), None)
        return [_viaje(v) for v in repo.viajes(conn, estado, periodo, unidad_id)]


@router.post('/viajes', status_code=201)
def crear_viaje(d: ViajeNuevo, token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        _abrir(conn, d.salida.isoformat(), VIAJE)
        u = repo.unidad(conn, d.unidad_id)
        if u is None:
            raise ErrorNegocio(422, 'DATOS', 'la unidad no existe')
        if not u['activa']:
            raise ErrorNegocio(409, 'ESTADO', f"la unidad {u['placa']} está de baja")
        otro = repo.en_ruta(conn, d.unidad_id)
        if otro:
            raise ErrorNegocio(409, 'ESTADO', f"la unidad {u['placa']} tiene en ruta el viaje {otro}: ciérrelo antes de programar otro")
        if d.odometro_salida < u['odometro']:
            raise ErrorNegocio(422, 'DATOS', f"el odómetro de salida ({d.odometro_salida}) es menor que la última lectura de la unidad {u['placa']} ({u['odometro']})")
        p = repo.liquidado_desde(conn, d.salida.isoformat())
        if p:
            raise ErrorNegocio(409, 'ESTADO', f'el costo de transporte de {p} ya está liquidado: el viaje sale en un mes posterior')
        cliente = None
        if d.cliente_documento:
            t = repo.tercero(conn, d.cliente_documento)
            if t is None:
                raise ErrorNegocio(422, 'DATOS', f'el cliente {d.cliente_documento} no está registrado como tercero')
            cliente = t['id']
        flete = d.flete
        if flete is None:
            tf = repo.tarifa_vigente(conn, d.origen, d.destino, cliente, d.salida.isoformat())
            if tf is None:
                raise ErrorNegocio(422, 'DATOS', f'indique el flete: no hay tarifa vigente para {d.origen} - {d.destino} al {d.salida.isoformat()}')
            if tf['modalidad'] == 'tonelada' and d.toneladas is None:
                raise ErrorNegocio(422, 'DATOS', f'la tarifa de {d.origen} - {d.destino} es por tonelada: indique las toneladas')
            flete = tf['precio'] if tf['modalidad'] == 'viaje' else (tf['precio'] * d.toneladas).quantize(Decimal('0.01'))
        centro = repo.centro(conn, 'PRO')
        if centro is None:
            raise ErrorNegocio(409, 'CONFIGURACION', 'la empresa no tiene el centro de costo PRO para los costos directos del viaje')
        doc = repo.crear_viaje(conn, {**d.model_dump(exclude={'cliente_documento'}), 'flete': flete, 'salida': d.salida.isoformat(), 'cliente_id': cliente, 'placa': u['placa']},
                               centro['id'])
        return _viaje(repo.viaje(conn, doc))


@router.get('/viajes/{viaje_id}')
def ver_viaje(viaje_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        _abrir(conn, date.today().isoformat(), None)
        return _viaje(_existe(repo.viaje(conn, viaje_id), 'viaje'))


@router.post('/viajes/{viaje_id}/cierre')
def cerrar_viaje(d: Cierre, viaje_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    """Cierra el viaje con la llegada y el odómetro; el recorrido va a Activo fijo como lectura de uso de la unidad (km del mes)."""
    with transaccion(token) as conn:
        _abrir(conn, d.llegada.isoformat(), VIAJE)
        v = _existe(repo.viaje(conn, viaje_id), 'viaje')
        if v['estado'] != 'en_ruta':
            raise ErrorNegocio(409, 'ESTADO', f"el viaje {v['registro']} ya está {v['estado']}")
        if d.llegada.isoformat() < v['salida']:
            raise ErrorNegocio(422, 'DATOS', f"la llegada es anterior a la salida ({v['salida']})")
        if d.odometro_llegada <= v['odometro_salida']:
            raise ErrorNegocio(422, 'DATOS', f"el odómetro de llegada debe ser mayor que el de salida ({v['odometro_salida']})")
        p = repo.liquidado_desde(conn, d.llegada.isoformat())
        if p:
            raise ErrorNegocio(409, 'ESTADO', f'el costo de transporte de {p} ya está liquidado: el viaje se cierra en un mes posterior')
        repo.cerrar_viaje(conn, viaje_id, v['unidad_id'], d.llegada.isoformat(), d.odometro_llegada)
        km = (d.odometro_llegada - v['odometro_salida']).quantize(KM)
        eventos.publicar(conn, 'transporte.recorrido', viaje_id, {'recorrido': {'placa': v['placa'], 'periodo': d.llegada.isoformat()[:7], 'km': str(km)},
                                                                   'glosa': f"Recorrido del viaje {v['registro']}"}, d.llegada.isoformat(), solo=('activo_fijo',))
        return _viaje(repo.viaje(conn, viaje_id))


@router.post('/viajes/{viaje_id}/anulacion')
def anular_viaje(viaje_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    """Anula el viaje en ruta que aún no tiene costos cargados."""
    with transaccion(token) as conn:
        _abrir(conn, date.today().isoformat(), VIAJE)
        v = _existe(repo.viaje(conn, viaje_id), 'viaje')
        if v['estado'] != 'en_ruta':
            raise ErrorNegocio(409, 'ESTADO', f"solo se anula un viaje en ruta: el {v['registro']} está {v['estado']}")
        if v['costo_directo'] != 0:
            raise ErrorNegocio(409, 'ESTADO', f"el viaje {v['registro']} tiene costos cargados (S/ {v['costo_directo']}): anule primero esos comprobantes o vales")
        repo.anular_viaje(conn, viaje_id)
        return _viaje(repo.viaje(conn, viaje_id))


# ---- liquidación del costo por kilómetro ----
class Liquidacion(BaseModel):
    model_config = ConfigDict(extra='forbid')
    periodo: str = Field(pattern=PERIODO_RE)


def _reparto(total: Decimal, kms: list[Decimal]) -> list[Decimal]:
    """Proporcional al km, redondeado a céntimos, el último toma la diferencia (el reparto que exige el motor, 308)."""
    suma, acum, r = sum(kms), Decimal('0'), []
    for i, k in enumerate(kms):
        v = total - acum if i == len(kms) - 1 else (total * k / suma).quantize(Decimal('0.01'))
        acum += v
        r.append(v)
    return r


@router.post('/liquidaciones', status_code=201)
def liquidar(d: Liquidacion, token: str = Depends(token_actual)):
    a, m = int(d.periodo[:4]), int(d.periodo[5:])
    fin = date(a, m, calendar.monthrange(a, m)[1]).isoformat()
    with transaccion(token) as conn:
        _abrir(conn, fin, VIAJE)
        if repo.liquidado(conn, d.periodo):
            raise ErrorNegocio(409, 'EXISTE', f'el costo de transporte de {d.periodo} ya está liquidado')
        if repo.liquidado_desde(conn, fin):
            raise ErrorNegocio(409, 'ESTADO', f'ya hay un mes posterior liquidado ({repo.liquidado_desde(conn, fin)}): se liquida un mes tras otro')
        plan, resumen = [], []
        for u in repo.unidades(conn):
            p = repo.pool(conn, u['centro_costo'], d.periodo)
            vs = repo.cerrados_del_mes(conn, u['id'], d.periodo)
            km = sum((v['km'] for v in vs), Decimal('0.0'))
            cif = Decimal(p['cif_fijo']) + Decimal(p['cif_variable'])
            if not vs and cif == 0:
                continue
            for comp in ('cif_fijo', 'cif_variable'):
                importe = Decimal(p[comp])
                if importe <= 0:
                    continue
                if vs:
                    plan.append(('distribuir', p['objeto'], comp, [{'objeto': v['objeto'], 'importe': str(x), 'base': str(v['km'])}
                                                                    for v, x in zip(vs, _reparto(importe, [v['km'] for v in vs])) if x > 0]))
                else:
                    plan.append(('baja', p['objeto'], comp, importe))
            resumen.append({'unidad_id': u['id'], 'km': km, 'viajes': len(vs), 'costo_centro': cif, 'costo_directo': sum((v['directo'] for v in vs), Decimal('0.00')),
                            'no_absorbido': Decimal('0.00') if vs else cif})
        if not resumen:
            raise ErrorNegocio(409, 'SIN_DATOS', f'no hay viajes cerrados ni CIF de las unidades en {d.periodo}: lleve antes el CIF desde Contabilidad')
        doc = repo.crear_liquidacion(conn, d.periodo, fin)

        def libro(evento: str) -> None:
            for n, (que, origen, comp, x) in enumerate(plan, 1):
                if que == 'distribuir':
                    repo.distribuir(conn, f'trp:{n}', doc, evento, d.periodo, origen, comp, x)
                else:
                    repo.baja(conn, f'trp:{n}', doc, evento, d.periodo, origen, x)
        eventos.publicar(conn, 'transporte.liquidacion', doc, {'glosa': f'Costo de transporte por kilómetro {d.periodo}'}, fin, solo=('contabilidad',), preparar=libro)
        for r in resumen:
            repo.guardar_unidad(conn, doc, r)
        return repo.liquidacion(conn, d.periodo)


@router.get('/liquidaciones/{periodo}')
def ver_liquidacion(periodo: str = Path(pattern=PERIODO_RE), token: str = Depends(token_actual)):
    """La liquidación del mes: costo por km de cada unidad y el resultado de cada viaje (flete menos costo directo y de la unidad)."""
    with transaccion(token) as conn:
        _abrir(conn, date.today().isoformat(), None)
        li = _existe(repo.liquidacion(conn, periodo), f'liquidación de {periodo}')
        vs = [_viaje(v) for v in repo.viajes(conn, 'cerrado', periodo, None)]
        flete, costo = sum((v['flete'] for v in vs), Decimal('0.00')), sum((v['costo_total'] for v in vs), Decimal('0.00'))
        facturado = sum((v['facturado'] for v in vs), Decimal('0.00'))
        return {**li, 'viajes': vs, 'flete': flete, 'costo': costo, 'margen': flete - costo, 'facturado': facturado,
                'margen_facturado': facturado - costo,
                'km': sum((v['km'] for v in vs), Decimal('0.0')), 'no_absorbido': sum((u['no_absorbido'] for u in li['unidades']), Decimal('0.00'))}
