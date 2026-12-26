import os

from playwright.sync_api import sync_playwright
url = 'http://localhost:8765'
RUTAS = ['tablero', 'ordenes-servicio', 'orden-servicio/nueva', 'cupones', 'horas', 'destajo', 'calidad', 'modelos', 'operaciones', 'operarios', 'parametros-taller',
         'venta-nueva', 'ventas', 'sire-ventas', 'compra-nueva', 'compras', 'sire-compras', 'existencias', 'kardex-valorizado', 'vale-salida', 'inventario-inicial',
         'ordenes', 'costos', 'asientos', 'asiento-nuevo', 'documento-contable', 'diferencia-cambio', 'diario', 'mayor', 'balance', 'cuentas', 'plantillas', 'periodos',
         'terceros', 'items', 'rubros', 'almacenes', 'centros', 'unidades', 'documentos', 'kardex', 'conciliacion', 'auditoria', 'usuarios', 'roles', 'sire-credenciales',
         # edición Contable (15/12/2026): carga inicial, tesorería, controles tributarios y estudio contable
         'carga-inicial', 'datos-empresa', 'emision-electronica', 'expedientes', 'requerimientos-sunat', 'no-habidos', 'guias-sin-factura',
         'por-cobrar', 'por-pagar', 'caja-bancos', 'conciliacion-bancaria', 'control-cartera', 'bancarizacion',
         'panel-estudio', 'calendario-estudio', 'tareas-estudio', 'clientes-estudio', 'avisos-estudio']
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page(viewport={'width': 1366, 'height': 860}, device_scale_factor=1.5)
    pg.goto(url); pg.wait_for_timeout(800); pg.screenshot(path='/tmp/man/img/login.png')
    pg.fill('input[type=email]', os.environ['NEXIA_MANUAL_CORREO']); pg.fill('input[type=password]', os.environ['NEXIA_MANUAL_CLAVE']); pg.click('button:has-text("Ingresar")'); pg.wait_for_timeout(1500)
    for r in RUTAS:
        pg.goto(f'{url}/#/{r}'); pg.wait_for_timeout(1300)
        pg.screenshot(path=f"/tmp/man/img/{r.replace('/', '_')}.png")
    # detalles: primera fila de listas
    for lista, nombre in [('ordenes-servicio', 'orden_detalle'), ('asientos', 'asiento_detalle'), ('modelos', 'modelo_detalle'), ('ordenes', 'orden_costo'), ('existencias', 'kardex_click')]:
        pg.goto(f'{url}/#/{lista}'); pg.wait_for_timeout(1200)
        fila = pg.locator('table tbody tr').first
        if fila.count():
            fila.click(); pg.wait_for_timeout(1500); pg.screenshot(path=f'/tmp/man/img/{nombre}.png', full_page=True)
    pg.goto(f'{url}/#/orden-servicio/nueva'); pg.wait_for_timeout(1000)
    b.close()
