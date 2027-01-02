"""Núcleo: terceros, consulta y mantenimiento de maestros (centros de costo, rubros e ítems)."""
from datetime import date
from typing import Literal

from fastapi import APIRouter, Depends, Path, Query
from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.comun.errores import ErrorNegocio
from app.comun.ruc import ruc_valido
from app.comun.sesion import token_actual
from app.db import transaccion
from app.nucleo import repositorio as repo

router = APIRouter(prefix='/api', tags=['núcleo'])
UUID_RE = r'^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$'


class TerceroNuevo(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)
    tipo_documento: Literal['0', '1', '4', '6', '7', 'A']
    numero_documento: str = Field(min_length=1, max_length=15, pattern=r'^[0-9A-Za-z-]+$')
    nombre: str = Field(min_length=1, max_length=250)
    es_cliente: bool = False
    es_proveedor: bool = False
    es_trabajador: bool = False
    es_taller: bool = False


class TerceroCambio(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)
    nombre: str = Field(min_length=1, max_length=250)
    es_cliente: bool
    es_proveedor: bool
    es_trabajador: bool
    es_taller: bool


def _validar_documento(d: TerceroNuevo) -> None:
    largo = {'1': 8, '6': 11}
    if d.tipo_documento in largo and (len(d.numero_documento) != largo[d.tipo_documento] or not d.numero_documento.isdigit()):
        raise ErrorNegocio(422, 'DATOS', f'el documento tipo {d.tipo_documento} exige {largo[d.tipo_documento]} dígitos')
    if d.tipo_documento == '6' and not ruc_valido(d.numero_documento):
        raise ErrorNegocio(422, 'DATOS', 'el RUC no es válido: no cumple el dígito verificador de SUNAT')


@router.get('/terceros')
def listar_terceros(buscar: str | None = Query(default=None, max_length=60), limite: int = Query(default=50, ge=1, le=200),
                    desde: int = Query(default=0, ge=0), token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        return repo.terceros(conn, buscar or None, limite, desde)


@router.post('/terceros', status_code=201)
def crear_tercero(datos: TerceroNuevo, token: str = Depends(token_actual)):
    _validar_documento(datos)
    with transaccion(token) as conn:
        return repo.crear_tercero(conn, datos.model_dump())


class Terceros(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)
    terceros: list[TerceroNuevo] = Field(min_length=1, max_length=5000)


@router.post('/terceros/importacion', status_code=201)
def importar_terceros(datos: Terceros, token: str = Depends(token_actual)):
    """D-224: carga inicial de clientes, proveedores y talleres, todo o nada. Si un documento se repite en la carga o ya está
    registrado, no entra ninguno."""
    vistos, repetidos = set(), set()
    for d in datos.terceros:
        try:
            _validar_documento(d)
        except ErrorNegocio as ex:
            raise ErrorNegocio(422, 'DATOS', f'{d.numero_documento}: {ex.mensaje}') from None
        k = (d.tipo_documento, d.numero_documento)
        (repetidos if k in vistos else vistos).add(k)
    if repetidos:
        raise ErrorNegocio(422, 'DATOS', f"documentos repetidos en la carga: {', '.join(sorted(n for _, n in repetidos))}")
    with transaccion(token) as conn:
        ya = repo.terceros_existentes(conn, [t for t, _ in vistos], [n for _, n in vistos])
        if ya:
            raise ErrorNegocio(409, 'EXISTE', f"ya registrados: {', '.join(ya[:20])}")
        for d in datos.terceros:
            repo.crear_tercero(conn, d.model_dump())
        return {'registrados': len(datos.terceros)}


@router.get('/terceros/{tercero_id}')
def ver_tercero(tercero_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        t = repo.tercero(conn, tercero_id)
    if not t:
        raise ErrorNegocio(404, 'NO_EXISTE', 'tercero inexistente')
    return t


@router.put('/terceros/{tercero_id}')
def cambiar_tercero(datos: TerceroCambio, tercero_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        t = repo.actualizar_tercero(conn, tercero_id, datos.model_dump())
    if not t:
        raise ErrorNegocio(404, 'NO_EXISTE', 'tercero inexistente')
    return t


@router.get('/sunat/ruc/{ruc}')
def consultar_ruc(ruc: str = Path(pattern=r'^[0-9]{11}$'), token: str = Depends(token_actual)):
    """D-095: razón social, estado, condición y domicilio fiscal del RUC según el padrón reducido de SUNAT cargado."""
    if not ruc_valido(ruc):
        raise ErrorNegocio(422, 'DATOS', 'el RUC no es válido: no cumple el dígito verificador de SUNAT')
    with transaccion(token) as conn:
        datos = repo.padron_ruc(conn, ruc)
    if not datos:
        raise ErrorNegocio(404, 'NO_EXISTE', 'el RUC no figura en el padrón de SUNAT cargado')
    return datos


@router.get('/maestros/{nombre}')
def maestro(nombre: Literal['rubros', 'items', 'unidades', 'centros_costo', 'almacenes'], token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        return repo.maestro(conn, nombre)


# ---- Mantenimiento de maestros (D-098) ----
CUENTA = Field(default=None, pattern=r'^[0-9]{6}$')


class Estricto(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)


class CentroCambio(Estricto):
    nombre: str = Field(min_length=1, max_length=80)
    destino: Literal['produccion', 'administracion', 'ventas', 'financiero']
    cuenta_destino: str | None = CUENTA
    cif: bool = False          # D-119: centro de costos indirectos de producción (solo con destino producción)

    @model_validator(mode='after')
    def cif_de_produccion(self):
        if self.cif and self.destino != 'produccion':
            raise ValueError('un centro CIF tiene destino producción')
        if self.cif and self.cuenta_destino:
            raise ValueError('un centro CIF no lleva cuenta de destino: su destino lo da la distribución del CIF (D-124)')
        return self


class CentroNuevo(CentroCambio):
    codigo: str = Field(pattern=r'^[A-Z0-9_]{1,12}$')


class RubroCambio(Estricto):
    nombre: str = Field(min_length=1, max_length=80)
    cuenta_compra: str | None = CUENTA
    cuenta_existencia: str | None = CUENTA
    cuenta_consumo: str | None = CUENTA
    cuenta_variacion: str | None = CUENTA
    cuenta_venta: str | None = CUENTA
    cuenta_costo_venta: str | None = CUENTA
    # D-247: tabla 5 del PLE para el registro de inventario permanente valorizado (13.1)
    tipo_existencia: Literal['01', '02', '03', '04', '05', '06', '07', '08', '09', '10', '91', '92', '93', '94', '95', '96', '97', '98', '99'] | None = None


class RubroNuevo(RubroCambio):
    codigo: str = Field(pattern=r'^[A-Z0-9_]{1,12}$')
    afecta_almacen: bool
    metodo_valuacion: Literal['promedio', 'identificacion_especifica'] = 'promedio'


class ItemCambio(Estricto):
    descripcion: str = Field(min_length=1, max_length=200)


class ItemNuevo(ItemCambio):
    codigo: str = Field(pattern=r'^[A-Za-z0-9._-]{1,40}$')
    tipo: Literal['hilo', 'tela', 'avio', 'prenda', 'servicio', 'suministro', 'agricola', 'otro']
    unidad_base: str = Field(pattern=r'^[A-Z0-9]{2,3}$')
    rubro_id: str = Field(pattern=UUID_RE)


def _cuentas(conn, *codigos: str | None) -> None:
    for c in codigos:
        if c and not repo.cuenta_imputable(conn, c):
            raise ErrorNegocio(422, 'DATOS', f'la cuenta {c} no existe en el plan o no es imputable')


def _destino(conn, codigo: str | None) -> None:
    _cuentas(conn, codigo)
    if codigo and repo.cuenta_pide_orden(conn, codigo):
        raise ErrorNegocio(422, 'DATOS', f'la cuenta {codigo} pide la orden como anexo: ese destino lo da Costos al imputar y distribuir (D-124)')


def _existe(dato, que: str):
    if dato is None:
        raise ErrorNegocio(404, 'NO_EXISTE', f'{que} inexistente')
    return dato


@router.post('/maestros/centros_costo', status_code=201)
def crear_centro(datos: CentroNuevo, token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        _destino(conn, datos.cuenta_destino)
        return repo.crear_centro(conn, datos.model_dump())


@router.put('/maestros/centros_costo/{centro_id}')
def cambiar_centro(datos: CentroCambio, centro_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        _destino(conn, datos.cuenta_destino)
        return _existe(repo.cambiar_centro(conn, centro_id, datos.model_dump()), 'centro de costo')


class AlmacenNuevo(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)
    codigo: str = Field(pattern=r'^[A-Z0-9_-]{1,20}$')
    nombre: str = Field(min_length=1, max_length=120)
    tipo: Literal['propio', 'en_tercero', 'saldos', 'segundas', 'tienda', 'transito'] = 'propio'


@router.post('/maestros/almacenes', status_code=201)
def crear_almacen(datos: AlmacenNuevo, token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        return repo.crear_almacen(conn, datos.model_dump())


@router.post('/maestros/rubros', status_code=201)
def crear_rubro(datos: RubroNuevo, token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        _cuentas(conn, *(getattr(datos, k) for k in repo.CUENTAS_RUBRO))
        return repo.crear_rubro(conn, datos.model_dump())


@router.put('/maestros/rubros/{rubro_id}')
def cambiar_rubro(datos: RubroCambio, rubro_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        _cuentas(conn, *(getattr(datos, k) for k in repo.CUENTAS_RUBRO))
        return _existe(repo.cambiar_rubro(conn, rubro_id, datos.model_dump()), 'rubro')


@router.post('/maestros/items', status_code=201)
def crear_item(datos: ItemNuevo, token: str = Depends(token_actual)):
    """La unidad y el rubro no se cambian después: alterarían el kárdex ya valorizado."""
    with transaccion(token) as conn:
        if not repo.unidad_existe(conn, datos.unidad_base):
            raise ErrorNegocio(422, 'DATOS', f'la unidad {datos.unidad_base} no existe')
        _existe(repo.rubro(conn, datos.rubro_id), 'rubro')
        return repo.crear_item(conn, datos.model_dump())


@router.put('/maestros/items/{item_id}')
def cambiar_item(datos: ItemCambio, item_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        return _existe(repo.cambiar_item(conn, item_id, datos.descripcion), 'ítem')


# ---- D-202: datos generales de la empresa (Configuración › Datos de la empresa) ----
class DatosEmpresa(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)
    nombre_comercial: str | None = Field(default=None, min_length=1, max_length=150)
    domicilio: str = Field(min_length=5, max_length=200)
    ubigeo: str | None = Field(default=None, pattern=r'^[0-9]{6}$')
    regimen_tributario: Literal['general', 'mype', 'especial'] | None = None
    ciiu: str | None = Field(default=None, pattern=r'^[0-9]{4}$')
    representante: str = Field(min_length=3, max_length=150)
    representante_documento: str = Field(pattern=r'^[0-9A-Z]{8,12}$')
    representante_cargo: str = Field(min_length=3, max_length=80)
    telefono: str | None = Field(default=None, pattern=r'^[0-9+() -]{6,20}$')
    correo: str | None = Field(default=None, max_length=120, pattern=r'^[^@\s]+@[^@\s]+\.[^@\s]+$')
    igv_tasa_especial: bool = False   # D-271: MYPE de restaurante, hotel o alojamiento turístico (Ley 31556)


@router.get('/empresa/datos')
def ver_datos_empresa(token: str = Depends(token_actual)):
    """RUC, razón social y moneda funcional del alta (no cambian aquí) y los datos generales que usan todos los módulos."""
    with transaccion(token) as conn:
        return repo.datos_empresa(conn)


@router.put('/empresa/datos')
def fijar_datos_empresa(datos: DatosEmpresa, token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        repo.fijar_datos_empresa(conn, datos.model_dump())
        return repo.datos_empresa(conn)


# ---- D-271: composición de la tasa del IGV (Ley 32387) y tasa especial de la MYPE de restaurantes y hoteles (Ley 31556, Ley 32219) ----
@router.get('/tasas-igv')
def tasas_igv(fecha: date | None = None, token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        f = fecha.isoformat() if fecha else repo.hoy_lima(conn)
        t = {(x['concepto'], x['codigo']): x for x in repo.tasas_igv(conn, f)}
        if ('ipm', 'general') not in t or ('igv', 'general') not in t:
            raise ErrorNegocio(422, 'DATOS', f'no hay tasas del IGV registradas para el {f}')
        ipm = t[('ipm', 'general')]['tasa']
        pct = lambda x: format(x * 100, '.2f')   # en porcentaje, como en el comprobante

        def tramo(codigo):
            x = t.get(('igv', codigo))
            return None if x is None else {'total': pct(x['tasa']), 'igv': pct(x['tasa'] - ipm), 'ipm': pct(ipm), 'base_legal': x['base_legal']}
        especial = bool(repo.datos_empresa(conn)['igv_tasa_especial'])
        return {'fecha': f, 'general': tramo('general'), 'especial': tramo('especial'), 'empresa_usa_especial': especial,
                'aplica': 'especial' if especial and ('igv', 'especial') in t else 'general'}
