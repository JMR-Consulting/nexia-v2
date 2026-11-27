"""Cliente de los servicios web del SIRE de SUNAT (D-104): token OAuth, solicitud de la propuesta por ticket, consulta del
ticket y descarga del archivo. Rutas según los manuales SIRE Compras v26 y Ventas v25 (SUNAT).

Este entorno de desarrollo no llega a SUNAT: el cliente se verifica en el servidor con las credenciales de la empresa
(P-56, P-59). Los errores de SUNAT se devuelven con su texto, sin las credenciales.
"""
import json
import time
import urllib.error
import urllib.parse
import urllib.request

SEGURIDAD = 'https://api-seguridad.sunat.gob.pe/v1/clientessol/{client_id}/oauth2/token/'
BASE = 'https://api-sire.sunat.gob.pe/v1/contribuyente/migeigv/libros'
LIBRO = {'compras': '080000', 'ventas': '140000'}
SOLICITUD = {'compras': '/rce/propuesta/web/propuesta/{per}/exportacioncomprobantepropuesta?codTipoArchivo=0&codOrigenEnvio=2',
             'ventas': '/rvie/propuesta/web/propuesta/{per}/exportapropuesta?codTipoArchivo=0'}


class ErrorSire(Exception):
    pass


def _pedir(url: str, datos: bytes | None = None, cabeceras: dict | None = None, binario: bool = False):
    req = urllib.request.Request(url, data=datos, headers=cabeceras or {}, method='POST' if datos is not None else 'GET')
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            cuerpo = r.read()
    except urllib.error.HTTPError as ex:
        detalle = ex.read()[:300].decode('utf-8', 'replace')
        raise ErrorSire(f'SUNAT respondió {ex.code}: {detalle}') from None
    except urllib.error.URLError as ex:
        raise ErrorSire(f'no se pudo conectar con SUNAT: {ex.reason}') from None
    return cuerpo if binario else json.loads(cuerpo or b'{}')


def token(cred: dict) -> str:
    datos = urllib.parse.urlencode({'grant_type': 'password', 'scope': 'https://api-sire.sunat.gob.pe', 'client_id': cred['client_id'],
                                    'client_secret': cred['client_secret'], 'username': f"{cred['ruc']}{cred['usuario_sol']}",
                                    'password': cred['clave_sol']}).encode()
    r = _pedir(SEGURIDAD.format(client_id=cred['client_id']), datos, {'Content-Type': 'application/x-www-form-urlencoded'})
    if 'access_token' not in r:
        raise ErrorSire('SUNAT no entregó el token: revise usuario SOL, clave, client_id y client_secret')
    return r['access_token']


def propuesta(cred: dict, libro: str, periodo: str, espera: float = 2.0, intentos: int = 30) -> tuple[bytes, str]:
    """Descarga la propuesta del periodo (AAAA-MM). Devuelve el archivo y su nombre."""
    per = periodo.replace('-', '')
    cab = {'Authorization': f'Bearer {token(cred)}', 'Accept': 'application/json'}
    ticket = _pedir(BASE + SOLICITUD[libro].format(per=per), cabeceras=cab).get('numTicket')
    if not ticket:
        raise ErrorSire('SUNAT no devolvió el ticket de la propuesta')
    consulta = (BASE + '/rvierce/gestionprocesosmasivos/web/masivo/consultaestadotickets?' +
                urllib.parse.urlencode({'perIni': per, 'perFin': per, 'page': 1, 'perPage': 20, 'numTicket': ticket}))
    for _ in range(intentos):
        r = _pedir(consulta, cabeceras=cab)
        reg = next(iter(r.get('registros') or []), {})
        if reg.get('codEstadoProceso') == '06' or reg.get('desEstadoProceso', '').lower().startswith('terminado'):
            archivo = next(iter(reg.get('archivoReporte') or []), {})
            nombre = archivo.get('nomArchivoReporte')
            if not nombre:
                raise ErrorSire('el ticket terminó sin archivo')
            url = (BASE + '/rvierce/gestionprocesosmasivos/web/masivo/archivoreporte?' +
                   urllib.parse.urlencode({'nomArchivoReporte': nombre, 'codTipoArchivoReporte': archivo.get('codTipoAchivoReporte') or 'null',
                                           'codLibro': LIBRO[libro], 'perTributario': per, 'codProceso': '10', 'numTicket': ticket}))
            return _pedir(url, cabeceras=cab, binario=True), nombre
        time.sleep(espera)
    raise ErrorSire('SUNAT no terminó de preparar la propuesta; intente nuevamente en unos minutos')
