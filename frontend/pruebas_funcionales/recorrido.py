"""Prueba funcional de la interfaz con Chrome sin interfaz (Playwright).

Recorre todas las pantallas del menú con un usuario real, verifica que cada una muestre su título y ningún error, y
ejecuta un flujo de escritura desde la pantalla (crear un rol). No guarda credenciales: se pasan como argumentos.

Uso: python recorrido.py <url> <correo> <clave> [carpeta_capturas]
"""
import sys
import uuid

from playwright.sync_api import sync_playwright

RUTAS = {'tablero': None, 'usuarios': 'Usuarios', 'roles': 'Roles y permisos', 'terceros': None, 'items': 'Productos y servicios', 'rubros': 'Rubros',
         'unidades': 'Unidades de medida', 'centros': 'Centros de costo', 'almacenes': 'Almacenes', 'documentos': None, 'kardex': 'Kárdex',
         'costos': 'Libro de costos', 'conciliacion': None, 'auditoria': 'Auditoría', 'asientos': 'Asientos', 'diario': None, 'mayor': None,
         'balance': None, 'cuentas': None, 'periodos': 'Periodos contables', 'asiento-nuevo': None}

# pantallas que en una empresa recién configurada ya tienen datos propios
CON_DATOS = {'usuarios', 'roles', 'cuentas', 'periodos', 'unidades', 'centros'}


def main(url, correo, clave, capturas=None):
    fallas, vistas = [], 0
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-proxy-server'])
        pg = b.new_page(viewport={'width': 1400, 'height': 900})
        pg.goto(url)
        pg.fill('input >> nth=0', correo); pg.fill('input[type=password]', clave); pg.click('button')
        pg.wait_for_selector('.lateral', timeout=8000)
        for ruta, titulo in RUTAS.items():
            pg.goto(f'{url}/#/{ruta}'); pg.wait_for_timeout(700)
            h2 = pg.locator('.contenido h2').first
            texto = h2.inner_text() if h2.count() else ''
            errores = pg.locator('.error').all_inner_texts()
            filas = pg.locator('table tbody tr').count()
            if ruta in CON_DATOS and filas == 0:
                errores = errores + ['la tabla no muestra datos']
            if not texto or (titulo and texto != titulo) or errores:
                fallas.append((ruta, texto, errores))
            vistas += 1
            if capturas:
                pg.screenshot(path=f'{capturas}/recorrido_{ruta}.png')
        # escritura desde la pantalla: crear un rol y verlo en la tabla
        codigo = 'rol_' + uuid.uuid4().hex[:8].translate(str.maketrans('0123456789', 'abcdefghij'))
        pg.goto(f'{url}/#/roles'); pg.wait_for_timeout(600)
        pg.fill('input[placeholder="almacenero"]', codigo); pg.click('text=Crear rol'); pg.wait_for_timeout(900)
        if codigo not in pg.locator('table').inner_text():
            fallas.append(('roles', 'el rol creado no aparece en la tabla', []))
        # un permiso sensible sin aprobación muestra el rechazo de la base en pantalla
        pg.select_option('select', label=codigo); pg.fill('input[placeholder="contabilidad.asiento.registrar"]', 'configuracion.periodo.reabrir')
        pg.click('text=Otorgar'); pg.wait_for_timeout(900)
        if 'falta la aprobación' not in ' '.join(pg.locator('.error').all_inner_texts()):
            fallas.append(('roles', 'no se mostró el rechazo del permiso sensible sin aprobación', []))
        b.close()
    print(f'{vistas} pantallas recorridas; rol {codigo} creado desde la interfaz; rechazo de permiso sensible mostrado; fallas: {fallas or "ninguna"}')
    return 1 if fallas else 0


if __name__ == '__main__':
    sys.exit(main(*sys.argv[1:]))
