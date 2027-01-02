"""NEX.IA v2 · API (fase 2: núcleo, plataforma y contabilidad) y servidor de la interfaz web."""
import os
from decimal import Decimal

from fastapi import FastAPI
from fastapi.encoders import ENCODERS_BY_TYPE
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy.exc import DBAPIError

from app.comun.errores import ErrorNegocio, manejar_db, manejar_negocio
from app.comun.registro import configurar_registro, middleware
from app.config import configuracion
from app.compras.router import router as compras
from app.compras.ordenes import router as compras_ordenes
from app.ventas.router import router as ventas
from app.ventas.baja_router import router as ventas_bajas
from app.ventas.guia_router import router as ventas_guias
from app.ventas.retencion_router import router as ventas_retenciones
from app.ventas.percepcion_router import router as ventas_percepciones
from app.ventas.reversion_router import router as ventas_reversiones
from app.ventas.cpe_router import router as ventas_cpe
import app.almacenes.consumidor  # noqa: F401,E402  (Almacenes registra el kárdex de los eventos)
import app.contabilidad.consumidor  # noqa: F401,E402  (Contabilidad se suscribe a los eventos de los módulos)
import app.costos.consumidor  # noqa: F401,E402  (Costos acumula lo imputado a órdenes y proyectos)
import app.tesoreria.consumidor  # noqa: F401,E402  (Tesorería arma la cartera por cobrar y por pagar)
import app.planillas.consumidor  # noqa: F401,E402  (Planillas recibe el destajo de Confección)
import app.confeccion.consumidor  # noqa: F401,E402  (Confección descuenta lo que la planilla mensual no retuvo)
import app.comercial.consumidor  # noqa: F401,E402  (Comercial sigue la producción de sus pedidos, D-147)
import app.textil.consumidor  # noqa: F401,E402  (Textil controla la factura del taller contra los kilos, D-154)
import app.manufactura.consumidor  # noqa: F401,E402  (Manufactura recibe lo que Comercial pide producir, D-167)
import app.activo_fijo.consumidor  # noqa: F401,E402  (Activo fijo suma el recorrido de los viajes a la lectura en km, D-207)
import app.ventas.consumidor  # noqa: F401,E402  (Ventas recibe los pagos con retención y los cobros con percepción del IGV, D-252, D-255)
import app.transporte.consumidor  # noqa: F401,E402  (Transporte guarda el flete facturado de cada viaje, D-215)
import app.estudio.consumidor  # noqa: F401,E402  (el estudio arma la cobranza de sus honorarios, D-218)
from app.almacenes.router import router as almacenes
from app.costos.router import router as costos
from app.confeccion.router import router as confeccion
from app.contabilidad.eeff_router import router as contabilidad_eeff
from app.contabilidad.ple_libro3 import router as contabilidad_ple_libro3
from app.contabilidad.router import router as contabilidad
from app.nucleo.router import router as nucleo
from app.nucleo.sire_router import router as sire
from app.plataforma.router import router as plataforma
from app.seguridad.roles_router import router as roles
from app.planillas.router import router as planillas
from app.planillas.obras import router as construccion_civil
from app.planillas.pagos import router as beneficios_planilla
from app.planillas.liquidaciones import router as liquidaciones_planilla
from app.planillas.plame import router as plame
from app.planillas.tregistro import router as tregistro
from app.planillas.descansos import router as descansos_planilla
from app.contabilidad.ple import router as ple
from app.contabilidad.fehaciencia import router as auditoria_fehaciencia
from app.tesoreria.cartera_inicial import router as cartera_inicial
from app.tesoreria.tributos import router as pago_tributos
from app.tesoreria.conciliacion import router as conciliacion_bancaria
from app.almacenes.inventario import router as inventario_fisico
from app.comercial.router import router as comercial
from app.activo_fijo.movimientos import router as activo_fijo_movimientos
from app.activo_fijo.router import router as activo_fijo
from app.activo_fijo.ple import router as activo_fijo_ple
from app.transporte.router import router as transporte
from app.transporte.flota import router as transporte_flota
from app.estudio.router import router as estudio
from app.caja_negocio.router import router as caja_negocio
from app.cobranza_cuotas.router import router as cobranza_cuotas
from app.visitas_campo.router import router as visitas_campo
from app.mi_puesto.router import router as mi_puesto
from app.comercial.drawback import router as comercial_drawback
from app.comercial.embarques import router as embarques
from app.comercial.rectificaciones import router as rectificaciones_dam
from app.textil.router import router as textil
from app.agro.router import router as agro
from app.agro.proceso import router as agro_proceso
from app.agro.despacho import router as agro_despacho
from app.agro.tablero import router as agro_tablero
from app.agro.campo import router as agro_campo
from app.plataforma.controles import router as controles
from app.plataforma.licencias import router as licencias
from app.manufactura.router import router as manufactura
from app.manufactura.corte import router as manufactura_corte
from app.manufactura.produccion import router as manufactura_produccion
from app.manufactura.acabado import router as manufactura_acabado
from app.manufactura.calidad import router as manufactura_calidad
from app.manufactura.pedidos import router as manufactura_pedidos
from app.manufactura.tablero import router as manufactura_tablero
from app.manufactura.proceso import router as manufactura_proceso
from app.manufactura.talleres import router as manufactura_talleres
from app.manufactura.paquetes import router as manufactura_paquetes
from app.contabilidad.expedientes import router as expedientes
from app.contabilidad.requerimientos import router as requerimientos_sunat
from app.contabilidad.guias import router as guias_remision
from app.contabilidad.vencimientos import router as vencimientos_propios
from app.tesoreria.controles import router as bancarizacion
from app.seguridad.router import router as seguridad
from app.tesoreria.router import router as tesoreria

VERSION = '2.0.0-fase2.1'
ENCODERS_BY_TYPE[Decimal] = lambda d: format(d, 'f')   # importes como texto exacto, nunca float


def crear_app() -> FastAPI:
    cfg = configuracion()
    configurar_registro()
    produccion = cfg.entorno == 'produccion'
    app = FastAPI(title='NEX.IA v2', version=VERSION, docs_url=None if produccion else '/api/docs', openapi_url=None if produccion else '/api/openapi.json')
    app.middleware('http')(middleware(produccion))
    if cfg.origenes_cors:
        app.add_middleware(CORSMiddleware, allow_origins=cfg.origenes_cors, allow_methods=['*'], allow_headers=['*'])
    app.add_exception_handler(DBAPIError, manejar_db)
    app.add_exception_handler(ErrorNegocio, manejar_negocio)

    @app.exception_handler(RequestValidationError)
    async def validacion(_, ex: RequestValidationError):
        return JSONResponse(status_code=422, content={'codigo': 'DATOS', 'mensaje': 'datos inválidos',
                                                      'detalle': [{'campo': '.'.join(str(x) for x in e['loc'][1:]), 'error': e['msg']} for e in ex.errors()]})

    @app.get('/api/salud')
    def salud():
        return {'estado': 'ok', 'version': VERSION}

    for r in (seguridad, roles, nucleo, plataforma, contabilidad, compras_ordenes, compras, ventas_bajas, ventas_guias, ventas_retenciones, ventas_percepciones, ventas_reversiones, ventas_cpe, ventas, almacenes, inventario_fisico, costos, confeccion, tesoreria, cartera_inicial, pago_tributos, conciliacion_bancaria, construccion_civil, beneficios_planilla, liquidaciones_planilla, plame, contabilidad_ple_libro3, contabilidad_eeff, ple, auditoria_fehaciencia, tregistro, descansos_planilla, planillas, comercial, embarques, rectificaciones_dam, activo_fijo_movimientos, activo_fijo_ple, activo_fijo, transporte, transporte_flota, comercial_drawback, textil, agro, agro_proceso, agro_despacho, agro_tablero, agro_campo, controles, licencias, expedientes, requerimientos_sunat, guias_remision, vencimientos_propios, bancarizacion, sire, manufactura, manufactura_corte, manufactura_produccion, manufactura_acabado, manufactura_calidad, manufactura_pedidos, manufactura_tablero, manufactura_proceso, manufactura_talleres, manufactura_paquetes, estudio, caja_negocio, cobranza_cuotas, mi_puesto, visitas_campo):
        app.include_router(r)
    dist = cfg.frontend_dist or os.path.join(os.path.dirname(__file__), '..', '..', 'frontend', 'dist')
    if os.path.isdir(dist):
        raiz = os.path.realpath(dist)
        app.mount('/assets', StaticFiles(directory=os.path.join(raiz, 'assets')), name='assets')

        @app.get('/{ruta:path}', include_in_schema=False)
        def spa(ruta: str):
            # D-228: solo archivos dentro de la carpeta de la interfaz; «//etc/passwd» o «..» nunca salen de ella
            if ruta == 'api' or ruta.startswith('api/'):
                return JSONResponse(status_code=404, content={'codigo': 'RUTA', 'mensaje': 'ruta inexistente'})
            archivo = os.path.realpath(os.path.join(raiz, ruta))
            if ruta and os.path.commonpath([raiz, archivo]) == raiz and os.path.isfile(archivo):
                return FileResponse(archivo)
            return FileResponse(os.path.join(raiz, 'index.html'))
    return app


app = crear_app()
