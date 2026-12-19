"""La empresa de demostración (D-231) se carga entera por la API y queda cuadrada: el CI avisa si un cambio del sistema la rompe."""
import sys
from datetime import date

import psycopg2
import pytest

from scripts.configurar_empresa import configurar
from scripts.demo_empresa import RUC_DEMO, Api, cargar, main
from tests.integration.utils.datos import cabecera, correo_nuevo, ejecutar


def test_carga_tres_meses_cuadrados_sin_eventos_pendientes_y_no_se_carga_dos_veces(cliente, url_admin_bd, monkeypatch):
    correo, clave = correo_nuevo('demo'), 'Demo-Prueba-2026'
    c = psycopg2.connect(url_admin_bd)
    e = configurar(c, RUC_DEMO, 'Demostración Contable S.A.C.', correo, clave, 'Contador de demostración', None, None, 'contable', 2026, es_estudio=True)
    c.commit(); c.close()
    api = Api(cliente, correo, clave)
    api.correo = correo
    assert cargar(api, date(2026, 12, 19)) == {'ventas': 36, 'compras': 18, 'desde': '2026-10-01', 'hasta': '2026-12-19'}
    assert ejecutar(url_admin_bd, 'SELECT sum(cargo) = sum(abono), count(DISTINCT asiento_id) FROM asiento_linea WHERE empresa_id = %s', (e,)) == [(True, 92)]   # 36 ventas, 18 compras, 20 cobros, 14 pagos, 1 PDT 621, 2 depreciaciones y la apertura
    assert ejecutar(url_admin_bd, "SELECT count(*) FROM evento_entrega WHERE empresa_id = %s AND estado <> 'procesado'", (e,)) == [(0,)]
    h = cabecera(api.h['Authorization'].split()[1])
    assert cliente.get('/api/controles/cartera', params={'fecha': '2026-12-19', 'solo_diferencias': 'true'}, headers=h).json()['diferencias'] == 0
    assert cliente.get('/api/estudio/panel', params={'periodo': '2026-11', 'al': '2026-12-19'}, headers=h).json()['resumen'] == {
        'vencida': 1, 'por_vencer': 8, 'pendiente': 2, 'presentada_tarde': 0, 'presentada': 6, 'sin_cronograma': 0}
    monkeypatch.setenv('NEXIA_MIGRACION_URL', url_admin_bd)
    monkeypatch.setenv('NEXIA_DEMO_CLAVE', clave)
    monkeypatch.setattr(sys, 'argv', ['demo_empresa.py'])
    with pytest.raises(SystemExit) as x:
        main()
    assert str(x.value) == f'[demo] la empresa de demostración {RUC_DEMO} ya existe: no se carga dos veces'


def test_sin_clave_de_demostracion_no_arranca(monkeypatch):
    monkeypatch.setenv('NEXIA_MIGRACION_URL', 'postgresql://x@127.0.0.1/x')
    monkeypatch.setenv('NEXIA_DEMO_CLAVE', 'corta')
    monkeypatch.setattr(sys, 'argv', ['demo_empresa.py'])
    with pytest.raises(SystemExit) as x:
        main()
    assert str(x.value) == '[demo] defina NEXIA_MIGRACION_URL y NEXIA_DEMO_CLAVE (10 caracteres o más)'
