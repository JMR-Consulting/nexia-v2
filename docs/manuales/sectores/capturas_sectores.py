"""Pantallazos de los manuales por sector (MAN-NX-12 a 18 y el pago de tributos de MAN-NX-10).

Antes: cargar cada base con cargar.py y levantar un servidor por base (uvicorn app.main:app) en el puerto que indica P:
8765 nexia_man_flota (esc_flota_planillas), 8766 nexia_man_tex, 8767 nexia_man_mfg, 8768 nexia_man_com, 8769 nexia_man_agro y 8771 la empresa de
demostración Contable (scripts/demo_empresa.py, clave en NEXIA_DEMO_CLAVE). Deja los PNG en /tmp/man/img; luego procesar.py y construir.js.
Uso: python capturas_sectores.py [puertos o nombres de detalle]
"""
import json
import os
import sys

from playwright.sync_api import sync_playwright


def cred(db):
    x = json.load(open(f'/tmp/man_{db}.json'))
    return x['correo'], x['clave']


P = {8765: (cred('nexia_man_flota'), ['activos-fijos', 'depreciacion-activos', 'cuadro-depreciacion', 'clases-activo', 'viajes-transporte', 'costo-kilometro',
        'tarifas-transporte', 'mantenimiento-transporte', 'unidades-transporte', 'planilla-mes', 'construccion-civil', 'beneficios', 'liquidaciones', 'descansos-medicos',
        'trabajadores', 't-registro', 'vencimientos', 'perfil-laboral', 'parametros-planilla']),
     8766: (cred('nexia_man_tex'), ['tablero-textil', 'partidas', 'ingreso-hilo', 'tolerancias-merma', 'defectos-textil']),
     8767: (cred('nexia_man_mfg'), ['tablero-manufactura', 'pedidos-producir', 'ordenes-produccion', 'ordenes-servicio-taller', 'control-produccion', 'minutos-colaborador',
        'costo-minuto', 'productos-proceso', 'etapas-produccion', 'descuentos-taller', 'ordenes-corte', 'calidad-produccion']),
     8768: (cred('nexia_man_com'), ['tablero-comercial', 'pedidos', 'tolerancias-embarque', 'rectificaciones-dam', 'drawback']),
     8769: (cred('nexia_man_agro'), ['tablero-agro', 'recepcion-balanza', 'liquidacion-productor', 'proceso-packing', 'pallets-despacho', 'fundos', 'campo-cosecha', 'ficha-producto', 'presentaciones']),
     8771: (('demo@nexia.pe', os.environ['NEXIA_DEMO_CLAVE']), ['pago-tributos'])}
C = {p: v[0] for p, v in P.items()}
D = [(8765, 'activos-fijos', 'af_ficha', [('clic', 'VEH-001')]),
     (8765, 'viajes-transporte', 'viaje_detalle', [('clic', 'VTR-1')]),
     (8766, 'tablero-textil', 'tablero-textil', [('fecha', 0, '2026-11-01')]),
     (8766, 'partidas', 'partida_detalle', [('clic', 'PTX-1')]),
     (8766, 'partidas', 'partida2_detalle', [('clic', 'PTX-2')]),
     (8767, 'ordenes-produccion', 'op_detalle', [('opcion', 0, 'Liquid'), ('clic', 'OPR-1')]),
     (8767, 'ordenes-servicio-taller', 'os_detalle', [('clic', 'OST-1')]),
     (8767, 'ordenes-corte', 'corte_detalle', [('clic', 'OCO-1')]),
     (8768, 'tablero-comercial', 'tablero-comercial', [('fecha', 0, '2026-11-01')]),
     (8768, 'pedidos', 'pedido_detalle', [('clic', 'PED-1')]),
     (8768, 'drawback', 'drawback_detalle', [('clic', '118-2026-13-000123')]),
     (8769, 'proceso-packing', 'proceso_detalle', [('clic', 'OPA-1')]),
     (8769, 'recepcion-balanza', 'recepcion_detalle', [('clic', 'TBR-3')]),
     (8769, 'campo-cosecha', 'campo-cosecha', [('opcion', 0, '2026')]),
     (8769, 'ficha-producto', 'ficha-producto', [('opcion', 0, 'PAP-SEC')])]


def entrar(b, port):
    pg = b.new_page(viewport={'width': 1366, 'height': 860}, device_scale_factor=1.5)
    pg.goto(f'http://localhost:{port}'); pg.wait_for_timeout(800)
    pg.fill('input[type=email]', C[port][0]); pg.fill('input[type=password]', C[port][1]); pg.click('button:has-text("Ingresar")'); pg.wait_for_timeout(1500)
    return pg


solo = sys.argv[1:]
with sync_playwright() as p:
    b = p.chromium.launch(); pgs = {}
    for port, (_, rutas) in P.items():
        if solo and str(port) not in solo:
            continue
        pg = pgs.setdefault(port, entrar(b, port))
        for r in rutas:
            pg.goto(f'http://localhost:{port}/#/{r}'); pg.wait_for_timeout(1400)
            pg.screenshot(path=f'/tmp/man/img/{r}.png', full_page=True)
    for port, ruta, nombre, acc in D:
        if solo and nombre not in solo and str(port) not in solo:
            continue
        pg = pgs.setdefault(port, entrar(b, port))
        pg.goto(f'http://localhost:{port}/#/tablero'); pg.wait_for_timeout(500); pg.goto(f'http://localhost:{port}/#/{ruta}'); pg.wait_for_timeout(1400)
        for a in acc:
            if a[0] == 'clic':
                pg.locator('table tbody tr', has_text=a[1]).first.click()
            elif a[0] == 'fecha':
                pg.locator('main input[type=date]').nth(a[1]).fill(a[2])
            elif a[0] == 'opcion':
                for s in pg.locator('main select').all():
                    o = [x for x in s.locator('option').all_text_contents() if a[2] in x]
                    if o:
                        s.select_option(label=o[0]); break
            pg.wait_for_timeout(1500)
        pg.screenshot(path=f'/tmp/man/img/{nombre}.png', full_page=True)
    b.close()
print('pantallazos listos')
