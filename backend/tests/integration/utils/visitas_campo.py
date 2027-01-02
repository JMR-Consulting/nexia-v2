"""Utilidad: lugares y visitadores para las pruebas de Visitas de campo (D-270) que no tratan de crearlos."""
from tests.integration.utils.datos import cabecera, token, usuario_con_rol

URL = '/api/visitas-campo'
# talleres de prueba en Lima (coordenadas a seis decimales)
TALLER_A = {'nombre': 'Taller A', 'latitud': -12.046374, 'longitud': -77.042793, 'radio_m': 150}
TALLER_B = {'nombre': 'Taller B', 'latitud': -11.990000, 'longitud': -77.060000, 'radio_m': 100}


def lugar(cliente_http, t: str, datos: dict) -> str:
    r = cliente_http.post(URL + '/lugares', headers=cabecera(t), json=datos)
    assert r.status_code == 201, r.text
    return r.json()['id']


def visitador(cliente_http, url_bd: str, empresa_id: str) -> tuple[str, str]:
    """Usuario con el rol visitador; devuelve su id y su token."""
    from tests.integration.utils.datos import ejecutar
    correo = usuario_con_rol(url_bd, empresa_id, 'visitador')
    uid = ejecutar(url_bd, 'SELECT id::text FROM usuario WHERE correo = %s', (correo,))[0][0]
    return uid, token(cliente_http, correo)


def jornada(cliente_http, t: str, punto: dict | None = None) -> dict:
    r = cliente_http.post(URL + '/jornada/inicio', headers=cabecera(t), json=punto or {'latitud': -12.05, 'longitud': -77.04, 'precision_m': 10})
    assert r.status_code == 201, r.text
    return r.json()


def llegada(cliente_http, t: str, lugar_id: str, lat: float, lon: float, precision: int = 8) -> dict:
    r = cliente_http.post(URL + '/visitas', headers=cabecera(t), json={'lugar_id': lugar_id, 'latitud': lat, 'longitud': lon, 'precision_m': precision})
    assert r.status_code == 201, r.text
    return r.json()


def salida(cliente_http, t: str, visita_id: str, lat: float, lon: float, nota: str | None = None) -> dict:
    cuerpo = {'latitud': lat, 'longitud': lon, 'precision_m': 9, **({'nota': nota} if nota else {})}
    r = cliente_http.post(f'{URL}/visitas/{visita_id}/salida', headers=cabecera(t), json=cuerpo)
    assert r.status_code == 200, r.text
    return r.json()
