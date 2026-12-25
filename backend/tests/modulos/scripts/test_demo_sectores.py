"""Las empresas de demostración por sector (D-241) se cargan por la API, entran con su usuario y su clave de demostración y quedan sin
diferencias de conciliación ni eventos pendientes; el CI avisa si un cambio del sistema rompe un escenario."""
import sys

from scripts.demo_sectores import SECTORES, main
from tests.integration.utils.datos import cabecera, ejecutar


def test_cada_sector_queda_cuadrado_con_su_usuario_y_no_se_carga_dos_veces(cliente, url_admin_bd, monkeypatch, capsys):
    clave = 'Demo-Sectores-2026'
    monkeypatch.setenv('NEXIA_MIGRACION_URL', url_admin_bd)
    monkeypatch.setenv('NEXIA_DEMO_CLAVE', clave)
    monkeypatch.setattr(sys, 'argv', ['demo_sectores.py', '--sector', 'todos'])
    main()
    assert capsys.readouterr().out.splitlines() == [f'[demo] {s}: lista; ingrese con demo.{s}@nexia.pe' for s in SECTORES]
    for s in SECTORES:
        r = cliente.post('/api/auth/login', json={'correo': f'demo.{s}@nexia.pe', 'clave': clave})
        assert r.status_code == 200, s
        h = cabecera(r.json()['token'])
        assert [x for x in cliente.get('/api/conciliacion', params={'periodo': '2026-12'}, headers=h).json() if x['diferencia'] not in ('0', '0.00')] == [], s
        # D-247: el registro de inventario permanente valorizado (13.1) de diciembre sale sin observaciones
        v = cliente.get('/api/contabilidad/ple/2026-12/130100/validacion', headers=h).json()
        assert v['observaciones'] == [], (s, v['observaciones'][:3])
        # D-249: el Libro de Inventarios y Balances al 31 de diciembre sale sin observaciones y los estados cuadran
        assert cliente.get('/api/contabilidad/eeff', params={'fecha': '2026-12-31'}, headers=h).json()['cuadra'], s
        for libro in ('030100', '030300', '030700', '031200', '031700', '032000'):
            v = cliente.get(f'/api/contabilidad/ple/inventarios-balances/2026-12-31/{libro}/validacion', headers=h).json()
            assert v['observaciones'] == [], (s, libro, v['observaciones'][:3])
        # D-253: flujos de efectivo, cambios en el patrimonio y resultados integrales cuadran y salen sin observaciones
        assert cliente.get('/api/contabilidad/eeff/complementarios', params={'fecha': '2026-12-31'}, headers=h).json()['cuadra'], s
        for libro in ('031800', '031900', '032400', '032500'):
            v = cliente.get(f'/api/contabilidad/ple/inventarios-balances/2026-12-31/{libro}/validacion', headers=h).json()
            assert v['observaciones'] == [], (s, libro, v['observaciones'][:3])
    assert ejecutar(url_admin_bd, """SELECT e.razon_social, (SELECT count(*) FROM evento_entrega x WHERE x.empresa_id = e.id AND x.estado <> 'procesado'),
                                            (SELECT sum(cargo) = sum(abono) FROM asiento_linea l WHERE l.empresa_id = e.id),
                                            (SELECT count(*) FROM tercero t WHERE t.empresa_id = e.id AND t.tipo_documento = '6' AND t.numero_documento NOT LIKE '2099999%%')
                                     FROM empresa e WHERE e.razon_social LIKE '%%Demostración S.A.C.' AND e.ruc LIKE '209999901%%' ORDER BY e.ruc""") == [
        ('Industrias Demostración S.A.C.', 0, True, 0), ('Tejidos Demostración S.A.C.', 0, True, 0), ('Confecciones Demostración S.A.C.', 0, True, 0),
        ('Exportadora Demostración S.A.C.', 0, True, 0),
        ('Agroexportadora Demostración S.A.C.', 0, True, 0), ('Taller de Confección Demostración S.A.C.', 0, True, 0)]
    monkeypatch.setattr(sys, 'argv', ['demo_sectores.py', '--sector', 'textil'])
    main()
    assert capsys.readouterr().out.splitlines() == ['[demo] textil: ya existe: no se carga dos veces']


def test_sin_clave_de_demostracion_no_arranca(monkeypatch):
    import pytest
    monkeypatch.setenv('NEXIA_MIGRACION_URL', 'postgresql://x')
    monkeypatch.setenv('NEXIA_DEMO_CLAVE', 'corta')
    monkeypatch.setattr(sys, 'argv', ['demo_sectores.py', '--sector', 'agro'])
    with pytest.raises(SystemExit) as x:
        main()
    assert str(x.value) == '[demo] defina NEXIA_MIGRACION_URL y NEXIA_DEMO_CLAVE (10 caracteres o más)'
