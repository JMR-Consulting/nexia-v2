"""Empresas de demostración por sector para prospectos (D-241): taller de confección, tejeduría, confeccionista con OP, exportadora y
agroexportadora y empresa con flota propia (transporte, activo fijo y planillas, D-246), con los mismos escenarios que los pantallazos de los manuales (scripts/demos/esc_*.py). Nombres y RUC ficticios.

Cada empresa entra con su propio usuario (demo.<sector>@nexia.pe) y la clave de NEXIA_DEMO_CLAVE; los escenarios se cargan por la API y,
al terminar, el usuario de carga queda con ese correo y esa clave. Si la empresa ya existe no se carga dos veces.
    local:    NEXIA_MIGRACION_URL=…  NEXIA_DATABASE_URL=…  NEXIA_CLAVE_CIFRADO=…  NEXIA_DEMO_CLAVE=…  python scripts/demo_sectores.py --sector todos
    Railway:  railway run python scripts/demo_sectores.py --sector confeccion   (con NEXIA_APP_CLAVE la API entra con el rol nexia_app)
"""
import argparse
import importlib
import os
import sys
from decimal import Decimal

import psycopg2

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from scripts.demo_empresa import ruc  # noqa: E402

SECTORES = {'confeccion': 'esc_confeccion', 'textil': 'esc_textil', 'manufactura': 'esc_mfg', 'comercial': 'esc_com', 'agro': 'esc_agro',
            'transporte': 'esc_flota_planillas'}   # D-246: flota con su activo fijo y planillas


def ruc_sector(mod) -> str:
    return ruc(10 + mod.N)        # 0 y 1 son la demo Contable y la distribuidora (D-231, D-238)


def cargar_sector(cliente, url: str, sector: str, clave: str) -> str | None:
    """Carga un sector; devuelve el correo de su usuario, o None si la empresa ya existía."""
    from tests.integration.utils.datos import cabecera, empresa, ejecutar, token
    from scripts.demos import rotular
    mod = importlib.import_module(f'scripts.demos.{SECTORES[sector]}')
    if ejecutar(url, 'SELECT 1 FROM empresa WHERE ruc = %s', (ruc_sector(mod),)):
        return None
    e = empresa(url, supervisor=False)
    mod.cargar(cliente, url, e, token, cabecera, ejecutar)
    # el inventario inicial de los escenarios entra al kárdex sin asiento: su apertura (cuenta de existencia contra 591101) va en Contabilidad
    ini = ejecutar(url, """SELECT min(mi.fecha)::text, rc.cuenta_existencia, sum(mi.costo_total)::text FROM movimiento_inventario mi
                            JOIN documento d ON d.empresa_id = mi.empresa_id AND d.id = mi.documento_id JOIN tipo_documento td ON td.id = d.tipo_documento_id
                            JOIN lote l ON l.empresa_id = mi.empresa_id AND l.id = mi.lote_id JOIN item i ON i.empresa_id = l.empresa_id AND i.id = l.item_id
                            JOIN rubro_cuenta rc ON rc.empresa_id = i.empresa_id AND rc.rubro_id = i.rubro_id
                            WHERE mi.empresa_id = %s AND td.codigo = 'SII' GROUP BY 2 ORDER BY 2""", (e['id'],))
    if ini:
        total = sum(Decimal(x[2]) for x in ini)
        r = cliente.post('/api/contabilidad/apertura', headers=cabecera(token(cliente, e['admin'])), json={'fecha': min(x[0] for x in ini), 'lineas': [
            *({'cuenta': x[1], 'cargo': x[2]} for x in ini), {'cuenta': '591101', 'abono': str(total)}]})
        assert r.status_code == 201, r.text
    rotular(url, e, mod.RAZON, ruc_sector(mod), 300 + mod.N * 20, ejecutar)
    correo = f'demo.{sector}@nexia.pe'
    ejecutar(url, "UPDATE usuario SET correo = %s, nombre = 'Jefe de operaciones', clave_hash = crypt(%s, gen_salt('bf')) WHERE correo = %s RETURNING 1",
             (correo, clave, e['admin']))
    return correo


def main():
    a = argparse.ArgumentParser(description='Empresas de demostración por sector (D-241)')
    a.add_argument('--sector', choices=(*SECTORES, 'todos'), required=True)
    x = a.parse_args()
    url, clave = os.environ.get('NEXIA_MIGRACION_URL'), os.environ.get('NEXIA_DEMO_CLAVE', '')
    if not url or len(clave) < 10:
        sys.exit('[demo] defina NEXIA_MIGRACION_URL y NEXIA_DEMO_CLAVE (10 caracteres o más)')
    if not os.environ.get('NEXIA_DATABASE_URL') and os.environ.get('NEXIA_APP_CLAVE'):
        from scripts.arranque_nube import url_app
        os.environ['NEXIA_DATABASE_URL'] = url_app(url, os.environ['NEXIA_APP_CLAVE'])
    psycopg2.connect(url).close()
    from fastapi.testclient import TestClient

    from app.main import app
    cliente = TestClient(app)
    for s in (SECTORES if x.sector == 'todos' else (x.sector,)):
        correo = cargar_sector(cliente, url, s, clave)
        print(f'[demo] {s}: ' + (f'lista; ingrese con {correo}' if correo else 'ya existe: no se carga dos veces'))


if __name__ == '__main__':
    main()
