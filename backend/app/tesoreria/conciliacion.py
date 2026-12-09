"""Tesorería · conciliación bancaria (D-196): extracto del banco por cuenta y periodo, cruce automático con los cobros y pagos de
Tesorería, conciliación manual y resumen: saldo según banco, saldo según libros, partidas en tránsito y partidas del banco sin
registrar en la empresa. Solo tablas de Tesorería, documentos y terceros (D-013)."""
from decimal import Decimal, InvalidOperation

from fastapi import APIRouter, Depends, File, Form, Path, UploadFile
from pydantic import BaseModel, ConfigDict, Field

from app.comun.errores import ErrorNegocio
from app.comun.sesion import token_actual
from app.db import transaccion
from app.tesoreria import extracto as lector
from app.tesoreria import repositorio as repo

router = APIRouter(prefix='/api/tesoreria', tags=['tesoreria'])
UUID_RE = r'^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$'
FECHA_RE = r'^[0-9]{4}-[0-9]{2}-[0-9]{2}$'
IMPORTE_RE = r'^-?[0-9]{1,12}(\.[0-9]{1,2})?$'
MAXIMO = 5 * 1024 * 1024
PERMISO = 'tesoreria.movimiento.registrar'


class Conciliar(BaseModel):
    model_config = ConfigDict(extra='forbid')
    movimiento_id: str | None = Field(pattern=UUID_RE)      # null deshace la conciliación de la línea


def _vista(conn, i: str) -> dict:
    x = repo.extracto(conn, i)
    if x is None:
        raise ErrorNegocio(404, 'NO_EXISTE', 'extracto inexistente')
    lineas = repo.lineas_extracto(conn, i)
    transito = repo.movimientos_por_conciliar(conn, x['cuenta_id'], x['hasta'])
    libros = repo.saldo_libros(conn, x['cuenta_id'], x['hasta'])['saldo']
    sin_registrar = sum((l['importe'] for l in lineas if not l['movimiento_id']), Decimal('0.00'))
    en_transito = sum((m['importe'] for m in transito), Decimal('0.00'))
    for l in lineas:
        l['fecha'] = l['fecha'].isoformat()
    for m in transito:
        m['fecha'] = m['fecha'].isoformat()
    return {**x, 'lineas': lineas, 'en_transito': transito,
            'resumen': {'saldo_banco': x['saldo_final'], 'banco_sin_registrar': sin_registrar, 'saldo_banco_ajustado': x['saldo_final'] - sin_registrar,
                        'saldo_libros': libros, 'en_transito': en_transito, 'saldo_libros_ajustado': libros - en_transito,
                        'diferencia': (libros - en_transito) - (x['saldo_final'] - sin_registrar)}}


def _importe(nombre: str, v: str) -> Decimal:
    try:
        return Decimal(v).quantize(Decimal('0.01'))
    except InvalidOperation as ex:
        raise ErrorNegocio(422, 'DATOS', f'{nombre} inválido') from ex


@router.post('/cuentas/{cuenta_id}/extractos', status_code=201)
async def cargar(cuenta_id: str = Path(pattern=UUID_RE), archivo: UploadFile = File(), saldo_inicial: str = Form(pattern=IMPORTE_RE),
                 saldo_final: str = Form(pattern=IMPORTE_RE), desde: str | None = Form(default=None, pattern=FECHA_RE),
                 hasta: str | None = Form(default=None, pattern=FECHA_RE), token: str = Depends(token_actual)):
    """Carga el extracto (CSV o Excel), comprueba que sus líneas cuadren con los saldos y concilia lo que pueda automáticamente."""
    contenido = await archivo.read(MAXIMO + 1)
    if len(contenido) > MAXIMO:
        raise ErrorNegocio(422, 'DATOS', 'el extracto supera 5 MB')
    si, sf = _importe('saldo inicial', saldo_inicial), _importe('saldo final', saldo_final)
    with transaccion(token) as conn:
        repo.exigir_permiso(conn, PERMISO)
        c = repo.cuenta(conn, cuenta_id)
        if c is None:
            raise ErrorNegocio(404, 'NO_EXISTE', 'cuenta de caja o banco inexistente')
        if c['tipo'] == 'caja':
            raise ErrorNegocio(422, 'DATOS', 'la caja no tiene extracto bancario: se concilia una cuenta de banco o la de detracciones')
        try:
            lineas = lector.leer(contenido)
        except lector.ExtractoInvalido as ex:
            raise ErrorNegocio(422, 'EXTRACTO', str(ex)) from ex
        primera, ultima = lector.rango(lineas)
        d, h = desde or primera.isoformat(), hasta or ultima.isoformat()
        if h < d or primera.isoformat() < d or ultima.isoformat() > h:
            raise ErrorNegocio(422, 'DATOS', f'las operaciones van del {primera.isoformat()} al {ultima.isoformat()}: el periodo del extracto debe cubrirlas')
        movido = sum((x['importe'] for x in lineas), Decimal('0.00'))
        if si + movido != sf:
            raise ErrorNegocio(422, 'DESCUADRE', f'el saldo inicial {si} más las operaciones {movido} da {si + movido}, no el saldo final {sf}: revise el archivo')
        otro = repo.extracto_superpuesto(conn, cuenta_id, d, h)
        if otro:
            raise ErrorNegocio(409, 'EXISTE', f"ya hay un extracto de la cuenta {c['codigo']} del {otro['desde']} al {otro['hasta']}")
        i = repo.crear_extracto(conn, cuenta_id, {'desde': d, 'hasta': h, 'saldo_inicial': si, 'saldo_final': sf,
                                                  'archivo': (archivo.filename or 'extracto').rsplit('/', 1)[-1].rsplit('\\', 1)[-1][:200]}, lineas)
        cruce = lector.cruzar([{**x, 'linea': n} for n, x in enumerate(lineas, 1)], repo.movimientos_por_conciliar(conn, cuenta_id, h))
        for linea, movimiento in cruce.items():
            repo.conciliar(conn, i, linea, movimiento, 'automatica')
        return _vista(conn, i)


@router.get('/cuentas/{cuenta_id}/extractos')
def listar(cuenta_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        if repo.cuenta(conn, cuenta_id) is None:
            raise ErrorNegocio(404, 'NO_EXISTE', 'cuenta de caja o banco inexistente')
        return repo.extractos(conn, cuenta_id)


@router.get('/extractos/{extracto_id}')
def ver(extracto_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    with transaccion(token) as conn:
        return _vista(conn, extracto_id)


@router.put('/extractos/{extracto_id}/lineas/{linea}')
def conciliar(d: Conciliar, extracto_id: str = Path(pattern=UUID_RE), linea: int = Path(ge=1, le=5000), token: str = Depends(token_actual)):
    """Concilia a mano la línea con un cobro o pago de la misma cuenta y el mismo importe, o la deja sin conciliar (movimiento_id null)."""
    with transaccion(token) as conn:
        repo.exigir_permiso(conn, PERMISO)
        x = repo.extracto(conn, extracto_id)
        if x is None:
            raise ErrorNegocio(404, 'NO_EXISTE', 'extracto inexistente')
        l = next((y for y in repo.lineas_extracto(conn, extracto_id) if y['linea'] == linea), None)
        if l is None:
            raise ErrorNegocio(404, 'NO_EXISTE', f'el extracto no tiene la línea {linea}')
        if d.movimiento_id is None:
            repo.conciliar(conn, extracto_id, linea, None, None)
            return _vista(conn, extracto_id)
        if l['movimiento_id']:
            raise ErrorNegocio(409, 'ESTADO', f"la línea {linea} ya está conciliada con {l['movimiento']}: deshaga esa conciliación primero")
        m = next((y for y in repo.movimientos_por_conciliar(conn, x['cuenta_id'], '9999-12-31') if y['id'] == d.movimiento_id), None)
        if m is None:
            raise ErrorNegocio(404, 'NO_EXISTE', f"el cobro o pago no es de la cuenta {x['cuenta']} o ya está conciliado")
        if m['importe'] != l['importe']:
            raise ErrorNegocio(422, 'DATOS', f"la línea es por {l['importe']} y el movimiento {m['registro']} por {m['importe']}: el importe con signo debe ser el mismo")
        repo.conciliar(conn, extracto_id, linea, d.movimiento_id, 'manual')
        return _vista(conn, extracto_id)


@router.delete('/extractos/{extracto_id}', status_code=204)
def eliminar(extracto_id: str = Path(pattern=UUID_RE), token: str = Depends(token_actual)):
    """Quita un extracto cargado por error con sus conciliaciones; los cobros y pagos no cambian."""
    with transaccion(token) as conn:
        repo.exigir_permiso(conn, PERMISO)
        if repo.extracto(conn, extracto_id) is None:
            raise ErrorNegocio(404, 'NO_EXISTE', 'extracto inexistente')
        repo.eliminar_extracto(conn, extracto_id)
