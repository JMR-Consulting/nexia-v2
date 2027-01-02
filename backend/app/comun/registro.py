"""Registro técnico y cabeceras de seguridad (D-118).

Una línea JSON por petición a /api en la salida estándar (la recoge el servidor: Railway, Docker): fecha, id de la
petición, método, ruta sin parámetros, estado, milisegundos e IP. Nunca cuerpos, tokens, correos ni claves.
El id va también en la cabecera X-Peticion-Id de la respuesta para ubicar el registro cuando un usuario reporta un error.
Los errores no previstos se registran con su traza y el mismo id.
"""
import json
import logging
import sys
import time
import uuid
from contextvars import ContextVar
from datetime import datetime, timezone

from fastapi.responses import JSONResponse

peticion_id: ContextVar[str] = ContextVar('peticion_id', default='-')
MAX_CUERPO = 25 * 1024 * 1024   # D-228: el archivo más grande que se sube es la propuesta SIRE (20 MB)

# D-270: el mapa de Visitas de campo carga los mosaicos de OpenStreetMap, y el celular del visitador usa su propio GPS (geolocation=(self))
CSP = ("default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob: https://tile.openstreetmap.org; font-src 'self' data:; "
       "connect-src 'self'; object-src 'none'; base-uri 'self'; form-action 'self'; frame-ancestors 'none'")


class _Json(logging.Formatter):
    def format(self, r: logging.LogRecord) -> str:
        d = {'fecha': datetime.fromtimestamp(r.created, timezone.utc).isoformat(timespec='milliseconds'), 'nivel': r.levelname,
             'registro': r.name, 'peticion': peticion_id.get()}
        if isinstance(r.msg, dict):
            d.update(r.msg)
        else:
            d['mensaje'] = r.getMessage()
        if r.exc_info:
            d['traza'] = self.formatException(r.exc_info)
        return json.dumps(d, ensure_ascii=False, default=str)


def configurar_registro() -> None:
    raiz = logging.getLogger('nexia')
    if not any(getattr(h, '_nexia', False) for h in raiz.handlers):
        h = logging.StreamHandler(sys.stdout); h.setFormatter(_Json()); h._nexia = True
        raiz.addHandler(h); raiz.setLevel(logging.INFO); raiz.propagate = False


def cabeceras_seguridad(ruta: str, produccion: bool) -> dict[str, str]:
    c = {'X-Content-Type-Options': 'nosniff', 'X-Frame-Options': 'DENY', 'Referrer-Policy': 'no-referrer',
         'Permissions-Policy': 'camera=(), microphone=(), geolocation=(self)', 'Cross-Origin-Opener-Policy': 'same-origin'}
    if not ruta.startswith('/api/docs'):      # la documentación interactiva carga su propio JavaScript
        c['Content-Security-Policy'] = CSP
    if ruta.startswith('/api/'):
        c['Cache-Control'] = 'no-store'
    if produccion:
        c['Strict-Transport-Security'] = 'max-age=31536000; includeSubDomains'
    return c


def middleware(produccion: bool):
    acceso = logging.getLogger('nexia.acceso')

    async def registrar(request, siguiente):
        pid = uuid.uuid4().hex[:12]
        marca = peticion_id.set(pid)
        inicio = time.perf_counter()
        estado = 500
        try:
            largo = request.headers.get('content-length', '')
            if largo.isdigit() and int(largo) > MAX_CUERPO:
                respuesta = JSONResponse(status_code=413, content={'codigo': 'TAMANO', 'mensaje': 'la petición supera 25 MB'})
            else:
                respuesta = await siguiente(request)
            estado = respuesta.status_code
        except Exception:
            logging.getLogger('nexia').exception('error no previsto')
            raise
        finally:
            if request.url.path.startswith('/api/'):
                acceso.info({'metodo': request.method, 'ruta': request.url.path, 'estado': estado,
                             'ms': round((time.perf_counter() - inicio) * 1000, 1), 'ip': request.client.host if request.client else '-'})
            peticion_id.reset(marca)
        for k, v in cabeceras_seguridad(request.url.path, produccion).items():
            respuesta.headers.setdefault(k, v)
        respuesta.headers['X-Peticion-Id'] = pid
        return respuesta
    return registrar
