import json
import logging

from app.comun.registro import CSP, _Json, cabeceras_seguridad, peticion_id


def test_cabeceras_de_seguridad_en_produccion_y_en_desarrollo():
    base = {'X-Content-Type-Options': 'nosniff', 'X-Frame-Options': 'DENY', 'Referrer-Policy': 'no-referrer',
            'Permissions-Policy': 'camera=(), microphone=(), geolocation=(self)', 'Cross-Origin-Opener-Policy': 'same-origin', 'Content-Security-Policy': CSP}
    assert cabeceras_seguridad('/api/compras', True) == {**base, 'Cache-Control': 'no-store', 'Strict-Transport-Security': 'max-age=31536000; includeSubDomains'}
    assert cabeceras_seguridad('/', False) == base
    assert 'Content-Security-Policy' not in cabeceras_seguridad('/api/docs', False)


def test_la_politica_solo_abre_los_mosaicos_del_mapa_y_el_gps_propio():
    assert "img-src 'self' data: blob: https://tile.openstreetmap.org;" in CSP
    assert "connect-src 'self';" in CSP and "script-src 'self';" in CSP
    assert cabeceras_seguridad('/api/x', False)['Permissions-Policy'] == 'camera=(), microphone=(), geolocation=(self)'


def test_el_registro_es_una_linea_json_con_el_id_de_la_peticion():
    marca = peticion_id.set('abc123')
    r = logging.LogRecord('nexia.acceso', logging.INFO, __file__, 1, {'metodo': 'GET', 'ruta': '/api/x', 'estado': 200, 'ms': 3.2, 'ip': '1.2.3.4'}, None, None)
    d = json.loads(_Json().format(r))
    peticion_id.reset(marca)
    assert {k: v for k, v in d.items() if k != 'fecha'} == {'nivel': 'INFO', 'registro': 'nexia.acceso', 'peticion': 'abc123', 'metodo': 'GET', 'ruta': '/api/x',
                                                          'estado': 200, 'ms': 3.2, 'ip': '1.2.3.4'}
