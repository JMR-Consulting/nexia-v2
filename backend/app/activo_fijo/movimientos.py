"""NEXIA Activo fijo AF.2 (D-206): mejoras, traslados, bajas y ventas del bien, y carga de bienes desde Excel o CSV.

Los movimientos van en un periodo aún no depreciado. La baja y la venta exigen el bien depreciado hasta el mes anterior; no se deprecia en el
mes del retiro. Su asiento: cargo depreciación acumulada (39) y costo neto 655141, abono costo (33). La carga revisa todo el archivo y
registra los bienes solo si ninguna fila tiene error."""
import csv
import io
import unicodedata
from datetime import date, datetime
from decimal import Decimal
from typing import Literal

from fastapi import APIRouter, Depends, File, Path, UploadFile
from fastapi.responses import JSONResponse
from openpyxl import load_workbook
from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator

from app.activo_fijo import calculo
from app.activo_fijo import repositorio as repo
from app.activo_fijo.router import ADMINISTRAR, UUID_RE, Activo, _abrir, _datos_activo, _existe, _ficha
from app.comun.errores import ErrorNegocio
from app.comun.sesion import token_actual
from app.db import transaccion
from app.plataforma import eventos

router = APIRouter(prefix='/api/activo-fijo', tags=['activo_fijo'])
MAX_FILAS = 5000
COSTO_NETO = '655141'


class Movimiento(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)
    tipo: Literal['mejora', 'traslado', 'baja', 'venta']
    fecha: date
    motivo: str = Field(min_length=3, max_length=200)
    importe: Decimal | None = Field(default=None, gt=0, max_digits=18, decimal_places=2)
    comprobante: str | None = Field(default=None, min_length=3, max_length=40)
    vida_util_meses: int | None = Field(default=None, ge=1, le=1200)
    centro_costo: str | None = Field(default=None, pattern=r'^[A-Z0-9-]{1,20}$')
    ubicacion: str | None = Field(default=None, min_length=2, max_length=80)

    @model_validator(mode='after')
    def _coherente(self):
        if (self.tipo in ('mejora', 'venta')) != (self.importe is not None):
            raise ValueError('la mejora lleva su costo y la venta su precio sin IGV; el traslado y la baja no llevan importe')
        if self.vida_util_meses and self.tipo != 'mejora':
            raise ValueError('solo una mejora cambia la vida útil')
        if self.tipo == 'traslado' and not (self.centro_costo or self.ubicacion):
            raise ValueError('el traslado lleva el nuevo centro de costo, la nueva ubicación o ambos')
        if self.tipo != 'traslado' and (self.centro_costo or self.ubicacion):
            raise ValueError('el centro de costo y la ubicación solo cambian con un traslado')
        return self


@router.post('/activos/{activo_id}/movimientos', status_code=201)
def mover(d: Movimiento, activo_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    periodo = d.fecha.isoformat()[:7]
    with transaccion(token) as conn:
        _abrir(conn, d.fecha.isoformat(), ADMINISTRAR)
        a = _existe(repo.activo(conn, activo_id), 'activo')
        if a['estado'] != 'activo':
            raise ErrorNegocio(409, 'ESTADO', f"el activo {a['codigo']} ya está {'dado de baja' if a['estado'] == 'baja' else 'vendido'}")
        if d.fecha.isoformat() < a['adquisicion']:
            raise ErrorNegocio(422, 'DATOS', f"la fecha es anterior a la adquisición del bien ({a['adquisicion']})")
        ultimo = repo.ultimo_periodo(conn)
        if ultimo and periodo <= ultimo:
            raise ErrorNegocio(409, 'ESTADO', f'el periodo {periodo} ya está depreciado: el movimiento va en un periodo posterior a {ultimo}')
        ficha = _ficha(conn, activo_id)
        x = {'tipo': d.tipo, 'fecha': d.fecha.isoformat(), 'importe': d.importe, 'comprobante': d.comprobante, 'motivo': d.motivo,
             'vida_util_meses': None, 'cc_anterior': None, 'cc': None, 'ubicacion_anterior': None, 'ubicacion': None, 'costo': a['costo'],
             'acumulada': ficha['acumulada'], 'tributaria_acumulada': ficha['tributaria_acumulada']}
        if d.tipo == 'mejora':
            if d.vida_util_meses and a['metodo'] is None:
                raise ErrorNegocio(422, 'DATOS', f"el activo {a['codigo']} no se deprecia: la mejora no cambia su vida útil")
            if d.vida_util_meses and d.vida_util_meses < calculo.mes_de_vida(a['inicio'], periodo):
                raise ErrorNegocio(422, 'DATOS', f"la nueva vida útil ({d.vida_util_meses} meses) es menor que los meses que el bien ya lleva en uso")
            repo.mejorar(conn, activo_id, d.importe, d.vida_util_meses)
            x |= {'costo': a['costo'] + d.importe, 'vida_util_meses': d.vida_util_meses}
        elif d.tipo == 'traslado':
            if d.centro_costo:
                c = repo.centro_costo(conn, d.centro_costo)
                if c is None:
                    raise ErrorNegocio(422, 'DATOS', f'el centro de costo {d.centro_costo} no existe')
                if d.centro_costo == a['centro_costo'] and (not d.ubicacion or d.ubicacion == a['ubicacion']):
                    raise ErrorNegocio(422, 'DATOS', f"el activo {a['codigo']} ya está en el centro de costo {d.centro_costo}")
                x |= {'cc': c['id'], 'cc_anterior': repo.centro_costo(conn, a['centro_costo'])['id']}
            if d.ubicacion:
                x |= {'ubicacion': d.ubicacion, 'ubicacion_anterior': a['ubicacion']}
            repo.trasladar(conn, activo_id, x['cc'], d.ubicacion)
        else:
            previo = calculo.periodo_de(calculo.mes(periodo) - 1)
            hasta = repo.ultimo_del_bien(conn, activo_id)
            if a['metodo'] and a['inicio'][:7] <= previo and (hasta is None or hasta < previo):
                raise ErrorNegocio(409, 'ESTADO', f"deprecie el activo {a['codigo']} hasta el {previo} antes de {'darlo de baja' if d.tipo == 'baja' else 'venderlo'}")
        doc = repo.registrar_movimiento(conn, activo_id, x)
        if d.tipo in ('baja', 'venta'):
            repo.retirar(conn, activo_id, 'baja' if d.tipo == 'baja' else 'vendido', d.fecha.isoformat())
            k = repo.cuentas_del_bien(conn, activo_id)
            s = lambda v: format(v, 'f')
            lineas = [{'cuenta': k['cuenta_activo'], 'costo': s(a['costo'])}]
            if ficha['acumulada']:
                lineas.insert(0, {'cuenta': k['cuenta_acumulada'], 'acumulada': s(ficha['acumulada'])})
            datos = {'lineas': lineas, 'valor_neto': s(a['costo'] - ficha['acumulada']),
                     'glosa': f"{'Baja' if d.tipo == 'baja' else 'Venta'} del activo {a['codigo']} {a['descripcion']}: {d.motivo}"[:200]}
            _, r = eventos.publicar(conn, 'activo_fijo.retiro', doc, datos, d.fecha.isoformat())
            if 'contabilidad' in r and r['contabilidad']['asiento_id'] is None:
                raise ErrorNegocio(409, 'SIN_ASIENTO', 'el retiro del activo no genera asiento con la plantilla vigente')
        return _ficha(conn, activo_id)


# ---- carga de bienes desde Excel o CSV ----
COLUMNAS = ('codigo', 'descripcion', 'clase', 'centro_costo', 'adquisicion', 'inicio', 'costo', 'residual', 'metodo', 'vida_util_meses', 'unidades_vida',
            'tasa_tributaria', 'leasing', 'placa', 'marca', 'modelo', 'serie', 'ubicacion', 'comprobante', 'corte', 'acumulada_inicial', 'tributaria_inicial',
            'unidades_iniciales')
OBLIGATORIAS = ('codigo', 'descripcion', 'clase', 'centro_costo', 'adquisicion', 'costo')


def _clave(texto) -> str:
    t = unicodedata.normalize('NFKD', str(texto or '')).encode('ascii', 'ignore').decode().lower().strip()
    return t.replace(' ', '_').replace('.', '')


def _filas(contenido: bytes) -> list[list]:
    if contenido[:2] == b'PK':
        try:
            hoja = load_workbook(io.BytesIO(contenido), read_only=True, data_only=True).worksheets[0]
        except Exception as ex:   # noqa: BLE001 (archivo Excel dañado o de otro tipo)
            raise ErrorNegocio(422, 'DATOS', 'el archivo Excel no se puede leer') from ex
        return [list(f) for f in hoja.iter_rows(values_only=True)]
    try:
        texto = contenido.decode('utf-8-sig')
    except UnicodeDecodeError:
        texto = contenido.decode('latin-1')
    separador = max((';', ',', '\t'), key=texto[:2000].count)
    return [f for f in csv.reader(io.StringIO(texto), delimiter=separador)]


def _valor(campo: str, v):
    if v is None or (isinstance(v, str) and not v.strip()):
        return None
    if isinstance(v, datetime):
        return v.date().isoformat()
    if isinstance(v, date):
        return v.isoformat()
    if campo == 'leasing':
        return str(v).strip().lower() in ('si', 'sí', 'true', '1', 'x', 's')
    if campo in ('vida_util_meses',):
        return int(Decimal(str(v)))
    if isinstance(v, float):
        return format(Decimal(str(v)).quantize(Decimal('0.01')), 'f')
    t = str(v).strip()
    if campo in ('codigo', 'clase', 'centro_costo', 'placa'):
        t = t.upper()
    if campo in ('adquisicion', 'inicio') and len(t) == 10 and t[2] == '/':
        t = f'{t[6:]}-{t[3:5]}-{t[:2]}'
    return t


@router.post('/activos/importacion', status_code=201)
async def importar(archivo: UploadFile = File(), token: str = Depends(token_actual)):
    contenido = await archivo.read()
    if len(contenido) > 5_000_000:
        raise ErrorNegocio(422, 'DATOS', 'el archivo pasa de 5 MB')
    with transaccion(token) as conn:
        _abrir(conn, date.today().isoformat(), ADMINISTRAR)
        filas = [f for f in _filas(contenido) if any(str(x or '').strip() for x in f)]
        if len(filas) < 2:
            raise ErrorNegocio(422, 'DATOS', 'el archivo no trae títulos y bienes')
        titulos = [_clave(x) for x in filas[0]]
        faltan = [c for c in OBLIGATORIAS if c not in titulos]
        if faltan:
            raise ErrorNegocio(422, 'DATOS', f"faltan las columnas: {', '.join(faltan)}")
        if len(filas) - 1 > MAX_FILAS:
            raise ErrorNegocio(422, 'DATOS', f'el archivo pasa de {MAX_FILAS} bienes')
        ultimo = repo.ultimo_periodo(conn)
        errores, listos, codigos, placas = [], [], set(), set()
        for n, f in enumerate(filas[1:], 2):
            bruto = {t: f[i] for i, t in enumerate(titulos) if t in COLUMNAS and i < len(f)}
            try:
                d = Activo(**{k: v for k, v in ((k, _valor(k, v)) for k, v in bruto.items()) if v is not None})
                x = _datos_activo(conn, d)
                if d.codigo in codigos or (d.placa and d.placa in placas):
                    raise ErrorNegocio(422, 'DATOS', f'código o placa repetidos en el archivo: {d.codigo}')
                repetido = repo.activo_repetido(conn, d.codigo, d.placa)
                if repetido:
                    raise ErrorNegocio(422, 'DATOS', f'ya existe un activo con el {repetido}')
                if ultimo and d.corte and d.corte < ultimo:
                    raise ErrorNegocio(422, 'DATOS', f'el corte {d.corte} es anterior a la última depreciación registrada ({ultimo})')
                codigos.add(d.codigo)
                if d.placa:
                    placas.add(d.placa)
                listos.append(x)
            except ValidationError as ex:
                errores.append({'fila': n, 'mensaje': '; '.join(f"{'.'.join(map(str, e['loc'])) or 'fila'}: {e['msg']}" for e in ex.errors())})
            except ErrorNegocio as ex:
                errores.append({'fila': n, 'mensaje': ex.mensaje})
            except (ArithmeticError, ValueError) as ex:
                errores.append({'fila': n, 'mensaje': f'valor no válido: {ex}'})
        if errores:
            return JSONResponse(status_code=422, content={'codigo': 'DATOS', 'mensaje': f'{len(errores)} de {len(filas) - 1} filas con errores: no se registró ningún bien',
                                                          'errores': errores[:200]})
        for x in listos:
            repo.crear_activo(conn, x)
        return {'registrados': len(listos), 'costo': format(sum((Decimal(str(x['costo'])) for x in listos), Decimal('0.00')), 'f'),
                'acumulada_inicial': format(sum((Decimal(str(x['acumulada_inicial'])) for x in listos), Decimal('0.00')), 'f')}
