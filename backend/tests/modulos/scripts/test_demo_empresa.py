"""Las empresas de demostración (D-231, D-238) se carga entera por la API y queda cuadrada: el CI avisa si un cambio del sistema la rompe."""
import sys
from datetime import date

import psycopg2
import pytest

from scripts.configurar_empresa import configurar
from scripts.demo_empresa import RUC_DEMO, RUC_DISTRIBUIDORA, Api, cargar, cargar_distribuidora, main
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


def test_la_distribuidora_enterprise_cuadra_el_kardex_con_la_contabilidad_y_deja_una_orden_por_facturar(cliente, url_admin_bd, monkeypatch):
    # D-238: compras con orden, recepción y factura (con ajuste de precio y diferencia de cambio, D-237), ventas con costo de ventas y transferencias
    correo, clave = correo_nuevo('demo'), 'Demo-Prueba-2026'
    c = psycopg2.connect(url_admin_bd)
    e = configurar(c, RUC_DISTRIBUIDORA, 'Demostración Distribuidora S.A.C.', correo, clave, 'Gerente de demostración', None, None, 'enterprise', 2026)
    c.commit(); c.close()
    api = Api(cliente, correo, clave)
    api.correo = correo
    assert cargar_distribuidora(api, date(2026, 12, 19)) == {'ordenes': 9, 'ventas': 57, 'compras': 16, 'desde': '2026-10-01', 'hasta': '2026-12-19'}
    assert ejecutar(url_admin_bd, "SELECT count(*) FROM evento_entrega WHERE empresa_id = %s AND estado <> 'procesado'", (e,)) == [(0,)]
    assert ejecutar(url_admin_bd, 'SELECT sum(cargo) = sum(abono) FROM asiento_linea WHERE empresa_id = %s', (e,)) == [(True,)]
    saldo = """SELECT sum(l.cargo - l.abono)::text FROM asiento_linea l JOIN cuenta k ON k.id = l.cuenta_id JOIN asiento a ON a.id = l.asiento_id
               WHERE l.empresa_id = %s AND a.estado = 'contabilizado' AND k.codigo = %s"""
    assert [ejecutar(url_admin_bd, saldo, (e, x))[0][0] for x in ('421101', '676101', '201111')] == ['-17760.00', '142.08', '86367.22']
    assert ejecutar(url_admin_bd, "SELECT tipo, costo_total::text FROM movimiento_inventario WHERE empresa_id = %s AND tipo LIKE 'precio%%'", (e,)) == [('precio_mas', '180.00')]
    h = cabecera(api.h['Authorization'].split()[1])
    assert [x['diferencia'] for x in cliente.get('/api/conciliacion', params={'periodo': '2026-12'}, headers=h).json() if x['clave'] == '201111'] == ['0.00']
    assert cliente.get('/api/controles/cartera', params={'fecha': '2026-12-19', 'solo_diferencias': 'true'}, headers=h).json()['diferencias'] == 0
    assert [(x['numero'], x['estado']) for x in cliente.get('/api/compras/ordenes', headers=h).json()][:2] == [('OCP-000009', 'emitida'), ('OCP-000008', 'en_curso')]
    # D-247: el 13.1 de los tres meses sale sin observaciones; el precio_mas sin cantidad va como ajuste (99)
    for p in ('2026-10', '2026-11', '2026-12'):
        v = cliente.get(f'/api/contabilidad/ple/{p}/130100/validacion', headers=h).json()
        assert (v['observaciones'], v['registros'] > 0) == ([], True), (p, v['observaciones'][:3])
    # D-249: el Libro de Inventarios y Balances al 31 de diciembre sale sin observaciones y los estados cuadran
    assert cliente.get('/api/contabilidad/eeff', params={'fecha': '2026-12-31'}, headers=h).json()['cuadra']
    for libro in ('030100', '030300', '030700', '031200', '031700', '032000'):
        v = cliente.get(f'/api/contabilidad/ple/inventarios-balances/2026-12-31/{libro}/validacion', headers=h).json()
        assert v['observaciones'] == [], (libro, v['observaciones'][:3])
    # D-253: flujos de efectivo, cambios en el patrimonio y resultados integrales cuadran y salen sin observaciones
    assert cliente.get('/api/contabilidad/eeff/complementarios', params={'fecha': '2026-12-31'}, headers=h).json()['cuadra']
    for libro in ('031800', '031900', '032400', '032500'):
        v = cliente.get(f'/api/contabilidad/ple/inventarios-balances/2026-12-31/{libro}/validacion', headers=h).json()
        assert v['observaciones'] == [], (libro, v['observaciones'][:3])
    monkeypatch.setenv('NEXIA_MIGRACION_URL', url_admin_bd)
    monkeypatch.setenv('NEXIA_DEMO_CLAVE', clave)
    monkeypatch.setattr(sys, 'argv', ['demo_empresa.py', '--edicion', 'enterprise'])
    with pytest.raises(SystemExit) as x:
        main()
    assert str(x.value) == f'[demo] la empresa de demostración {RUC_DISTRIBUIDORA} ya existe: no se carga dos veces'


def test_sin_clave_de_demostracion_no_arranca(monkeypatch):
    monkeypatch.setenv('NEXIA_MIGRACION_URL', 'postgresql://x@127.0.0.1/x')
    monkeypatch.setenv('NEXIA_DEMO_CLAVE', 'corta')
    monkeypatch.setattr(sys, 'argv', ['demo_empresa.py'])
    with pytest.raises(SystemExit) as x:
        main()
    assert str(x.value) == '[demo] defina NEXIA_MIGRACION_URL y NEXIA_DEMO_CLAVE (10 caracteres o más)'
