"""Prueba funcional de la interfaz con Chrome sin interfaz (Playwright).

Recorre todas las pantallas del menú con un usuario real, verifica que cada una muestre su título y ningún error, y
ejecuta un flujo de escritura desde la pantalla (crear un rol). No guarda credenciales: se pasan como argumentos.

Uso: python recorrido.py <url> <correo> <clave> [carpeta_capturas]
"""
import random
import sys
import datetime
import uuid

from playwright.sync_api import sync_playwright

RUTAS = {'tablero': None, 'usuarios': 'Usuarios', 'roles': 'Roles y permisos', 'terceros': None, 'items': 'Productos y servicios', 'rubros': 'Rubros',
         'unidades': 'Unidades de medida', 'centros': 'Centros de costo', 'almacenes': 'Almacenes', 'documentos': None, 'kardex': 'Kárdex',
         'costos': 'Libro de costos', 'conciliacion': None, 'auditoria': 'Auditoría', 'asientos': 'Asientos', 'diario': None, 'mayor': None,
         'balance': None, 'cuentas': None, 'periodos': 'Periodos contables', 'asiento-nuevo': None,
         'plantillas': 'Plantillas de asiento', 'documento-contable': 'Documento contable por plantilla', 'diferencia-cambio': 'Diferencia de cambio al cierre'}

# pantallas que en una empresa recién configurada ya tienen datos propios
CON_DATOS = {'usuarios', 'roles', 'cuentas', 'periodos', 'unidades', 'centros', 'plantillas'}


def ruc_valido_al_azar():
    """RUC con dígito verificador de SUNAT (módulo 11), como exige el alta de terceros desde v0.11."""
    base = '20' + ''.join(random.choice('0123456789') for _ in range(8))
    resto = 11 - sum(int(d) * p for d, p in zip(base, (5, 4, 3, 2, 7, 6, 5, 4, 3, 2))) % 11
    return base + str(resto % 10)


def main(url, correo, clave, capturas=None):
    fallas, vistas = [], 0
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-proxy-server'])
        pg = b.new_page(viewport={'width': 1400, 'height': 900}, accept_downloads=True)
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
        # otorgar un permiso no sensible y revocarlo desde el chip (D-097)
        pg.fill('input[placeholder="contabilidad.asiento.registrar"]', 'nucleo.maestro.administrar'); pg.click('text=Otorgar'); pg.wait_for_timeout(900)
        pg.click(f'button[aria-label="Revocar nucleo.maestro.administrar de {codigo}"]'); pg.wait_for_timeout(900)
        fila = pg.locator('tr', has_text=codigo).inner_text()
        if 'nucleo.maestro.administrar' in fila:
            fallas.append(('roles', 'no se revocó el permiso desde la pantalla', [fila]))
        # maestros desde la pantalla (D-098): rubro de servicios, ítem en ese rubro y centro de costo con su cuenta
        sufijo = uuid.uuid4().hex[:4].upper().translate(str.maketrans('0123456789', 'GHIJKLMNOP'))
        pg.goto(f'{url}/#/rubros'); pg.wait_for_timeout(700)
        pg.click('text=Nuevo'); pg.fill('label:has-text("Código") input', f'S{sufijo}'); pg.fill('label:has-text("Nombre") input', 'Servicios profesionales')
        pg.fill('label:has-text("Cuenta de compra") input', '639101')
        pg.click('text=Guardar'); pg.wait_for_timeout(900)
        if f'S{sufijo}' not in pg.locator('table').inner_text():
            fallas.append(('rubros', 'el rubro creado no aparece', ' '.join(pg.locator('.error').all_inner_texts())))
        pg.goto(f'{url}/#/items'); pg.wait_for_timeout(900)
        pg.click('text=Nuevo'); pg.fill('label:has-text("Código") input', f'SRV-{sufijo}'); pg.fill('label:has-text("Descripción") input', 'Auditoría financiera')
        pg.locator('label:has-text("Tipo") select').select_option('servicio'); pg.locator('label:has-text("Unidad") select').select_option('ZZ')
        pg.locator('label:has-text("Rubro") select').select_option(label=f'S{sufijo} · Servicios profesionales')
        pg.click('text=Guardar'); pg.wait_for_timeout(900)
        fila = pg.locator('tr', has_text=f'SRV-{sufijo}')
        if not fila.count():
            fallas.append(('items', 'el ítem creado no aparece', ' '.join(pg.locator('.error').all_inner_texts())))
        else:
            fila.locator('text=Editar').click(); pg.fill('label:has-text("Descripción") input', 'Auditoría financiera anual')
            pg.click('text=Guardar cambios'); pg.wait_for_timeout(900)
            if 'Auditoría financiera anual' not in pg.locator('table').inner_text():
                fallas.append(('items', 'no se guardó la edición del ítem', []))
            elif capturas:
                pg.screenshot(path=f'{capturas}/recorrido_items.png')
        pg.goto(f'{url}/#/centros'); pg.wait_for_timeout(700)
        pg.click('text=Nuevo'); pg.fill('label:has-text("Código") input', f'C{sufijo}'); pg.fill('label:has-text("Nombre") input', 'Auditoría')
        pg.locator('label:has-text("Destino") select').select_option('administracion'); pg.fill('label:has-text("Cuenta de destino") input', '941101')
        pg.click('text=Guardar'); pg.wait_for_timeout(900)
        if '941101' not in pg.locator('tr', has_text=f'C{sufijo}').inner_text():
            fallas.append(('centros', 'el centro de costo creado no aparece con su cuenta', ' '.join(pg.locator('.error').all_inner_texts())))
        # exportación del diario y del balance a Excel y PDF (D-099)
        for ruta, formato in (('diario', 'Excel'), ('balance', 'PDF')):
            pg.goto(f'{url}/#/{ruta}'); pg.wait_for_timeout(800)
            with pg.expect_download(timeout=15000) as d:
                pg.click(f'button:has-text("{formato}")')
            archivo = d.value
            contenido = open(archivo.path(), 'rb').read()
            if not contenido.startswith(b'PK' if formato == 'Excel' else b'%PDF'):
                fallas.append((ruta, f'la descarga en {formato} no es un archivo válido', [archivo.suggested_filename]))
            elif capturas:
                archivo.save_as(f'{capturas}/{archivo.suggested_filename}')
        # alta de usuario con su rol y retiro del rol desde la pantalla (D-097)
        nuevo = f'asistente.{uuid.uuid4().hex[:6]}@prueba.pe'
        pg.goto(f'{url}/#/usuarios'); pg.wait_for_timeout(700)
        pg.fill('label:has-text("Correo") input', nuevo); pg.fill('label:has-text("Nombre") input', 'Asistente de prueba')
        pg.fill('label:has-text("Clave inicial") input', 'Clave-recorrido-2026')
        pg.locator('label:has-text("Rol") select').first.select_option(label='consulta'); pg.click('text=Crear usuario'); pg.wait_for_timeout(900)
        if nuevo not in pg.locator('table').inner_text():
            fallas.append(('usuarios', 'el usuario creado no aparece en la tabla', ' '.join(pg.locator('.error').all_inner_texts())))
        elif capturas:
            pg.screenshot(path=f'{capturas}/recorrido_usuario_nuevo.png')
        pg.click(f'button[aria-label="Quitar consulta a {nuevo}"]'); pg.wait_for_timeout(900)
        if nuevo in pg.locator('table').inner_text():
            fallas.append(('usuarios', 'no se quitó el rol desde la pantalla', []))
        # documento contable por plantilla: el motor genera el asiento desde la pantalla (v0.10)
        ruc = ruc_valido_al_azar()
        pg.evaluate("""async (ruc) => { const t = sessionStorage.getItem('nexia_token');
            await fetch('/api/terceros', {method: 'POST', headers: {'Content-Type': 'application/json', Authorization: 'Bearer ' + t},
              body: JSON.stringify({tipo_documento: '6', numero_documento: ruc, nombre: 'Proveedor del recorrido', es_proveedor: true, es_cliente: false, es_trabajador: false, es_taller: false})}) }""", ruc)
        pg.goto(f'{url}/#/documento-contable'); pg.wait_for_timeout(900)
        pg.locator('select').nth(0).select_option(label='servicio por pagar'); pg.wait_for_timeout(300)
        pg.locator('select').nth(1).select_option(label=f'Proveedor del recorrido ({ruc})')
        pg.fill('label:has-text("Glosa") input', 'Servicio registrado en el recorrido')
        for etq, v in (('Base', '100'), ('IGV', '18'), ('Total', '118')):
            pg.fill(f'label:has-text("{etq}") input[type=number]', v)
        pg.click('text=Registrar y confirmar'); pg.wait_for_timeout(1200)
        if 'Asiento generado' not in pg.locator('.contenido').inner_text() or pg.locator('table tbody tr').count() != 4:
            fallas.append(('documento-contable', 'no se generó el asiento desde la pantalla', pg.locator('.error').all_inner_texts()))
        elif capturas:
            pg.screenshot(path=f'{capturas}/recorrido_documento_generado.png')
        # registro de una factura de compra con su asiento automático (D-100 a D-103)
        pg.goto(f'{url}/#/compra-nueva'); pg.wait_for_timeout(1200)
        pg.locator('label:has-text("Proveedor") select').select_option(label=f'Proveedor del recorrido ({ruc})')
        pg.fill('label:has-text("Serie") input', 'F001'); pg.fill('label:has-text("Número") input', sufijo_num := str(uuid.uuid4().int)[:6])
        pg.locator('label:has-text("Producto o servicio") select').select_option(label=f'SRV-{sufijo} · Auditoría financiera anual')
        pg.fill('label:has-text("Valor de venta") input', '1000.00')
        pg.locator('label:has-text("Centro de costo") select').select_option('ADM')
        pg.click('button:has-text("Registrar")'); pg.wait_for_timeout(1500)
        if 'Compra registrada' not in pg.locator('h2').first.inner_text():
            fallas.append(('compras', 'no se registró la factura de compra', ' '.join(pg.locator('.error').all_inner_texts())))
        else:
            if capturas:
                pg.screenshot(path=f'{capturas}/recorrido_compra.png')
            pg.click('text=Ver asiento'); pg.wait_for_timeout(1000)
            texto = pg.locator('main').inner_text()
            if not all(x in texto for x in ('639101', '401111', '421201', '1,180.00')):
                fallas.append(('compras', 'el asiento de la compra no tiene las cuentas esperadas', [texto[:300]]))
            elif capturas:
                pg.screenshot(path=f'{capturas}/recorrido_compra_asiento.png')
        # D-104: propuesta SIRE subida como archivo; la factura recién registrada concilia y la que falta pasa a borrador
        hoy = datetime.date.today()
        titulos = ('RUC|Apellidos y Nombres o Razón social|Periodo|CAR SUNAT|Fecha de emisión|Fecha Vcto/Pago|Tipo CP/Doc.|Serie del CDP|Año|'
                   'Nro CP o Doc. Nro Inicial (Rango)|Nro Final (Rango)|Tipo Doc Identidad|Nro Doc Identidad|Apellidos Nombres/ Razón  Social|'
                   'BI Gravado DG|IGV / IPM DG|BI Gravado DGNG|IGV / IPM DGNG|BI Gravado DNG|IGV / IPM DNG|Valor Adq. NG|ISC|ICBPER|Otros Trib/ Cargos|'
                   'Total CP|Moneda|Tipo de Cambio')
        fila = lambda serie, num, base, igv, total: (f'20000000001|EMPRESA|{hoy:%Y%m}|CAR|{hoy:%d/%m/%Y}||01|{serie}|{hoy.year}|{num}||6|{ruc}|'
                                                     f'Proveedor del recorrido|{base}|{igv}|0.00|0.00|0.00|0.00|0.00|0.00|0.00|0.00|{total}|PEN|')
        archivo = '\n'.join([titulos, fila('F001', sufijo_num, '1000.00', '180.00', '1180.00'), fila('F002', sufijo_num, '200.00', '36.00', '236.00')]) + '\n'
        pg.goto(f'{url}/#/sire-compras'); pg.wait_for_timeout(1000)
        pg.set_input_files('input[type=file]', files=[{'name': 'propuesta.txt', 'mimeType': 'text/plain', 'buffer': archivo.encode('utf-8')}]); pg.wait_for_timeout(1500)
        texto = pg.locator('.contenido').inner_text()
        if 'Archivo: 2 comprobantes, 2 nuevos' not in texto or 'Falta en NEX.IA' not in texto:
            fallas.append(('sire', 'la propuesta SIRE no se cargó o no concilió la factura registrada', [texto[:400]]))
        else:
            pg.click('button:has-text("Crear borrador")'); pg.wait_for_timeout(1500)
            if 'Borrador creado' not in pg.locator('.contenido').inner_text():
                fallas.append(('sire', 'no se creó el borrador desde la propuesta', pg.locator('.error').all_inner_texts()))
            elif capturas:
                pg.screenshot(path=f'{capturas}/recorrido_sire_conciliacion.png')
        # D-107: factura de venta registrada desde la pantalla, con el ingreso en la cuenta de venta del rubro
        pg.evaluate("""async ([ruc, suf]) => { const t = sessionStorage.getItem('nexia_token');
            const h = {'Content-Type': 'application/json', Authorization: 'Bearer ' + t};
            const r = await (await fetch('/api/maestros/rubros', {method: 'POST', headers: h, body: JSON.stringify({codigo: 'VS' + suf.slice(0, 6).toUpperCase(),
              nombre: 'Servicios vendidos', afecta_almacen: false, cuenta_venta: '704101'})})).json();
            await fetch('/api/maestros/items', {method: 'POST', headers: h, body: JSON.stringify({codigo: 'VS-' + suf, descripcion: 'Consultoría tributaria',
              tipo: 'servicio', unidad_base: 'ZZ', rubro_id: r.id})});
            await fetch('/api/terceros', {method: 'POST', headers: h, body: JSON.stringify({tipo_documento: '6', numero_documento: ruc,
              nombre: 'Cliente del recorrido', es_cliente: true})}) }""", [ruc_cli := ruc_valido_al_azar(), sufijo])
        pg.goto(f'{url}/#/venta-nueva'); pg.wait_for_timeout(1200)
        pg.locator('label:has-text("Cliente") select').select_option(label=f'Cliente del recorrido ({ruc_cli})')
        pg.fill('label:has-text("Serie") input', 'F001'); pg.fill('label:has-text("Número") input', sufijo_num)
        pg.locator('label:has-text("Producto o servicio") select').select_option(label=f'VS-{sufijo} · Consultoría tributaria')
        pg.fill('label:has-text("Valor de venta") input', '2000.00')
        pg.click('button:has-text("Registrar")'); pg.wait_for_timeout(1500)
        if 'Venta registrada' not in pg.locator('h2').first.inner_text():
            fallas.append(('ventas', 'no se registró la factura de venta', ' '.join(pg.locator('.error').all_inner_texts())))
        else:
            pg.click('text=Ver asiento'); pg.wait_for_timeout(1000)
            texto = pg.locator('main').inner_text()
            if not all(x in texto for x in ('121201', '401111', '704101', '2,360.00')):
                fallas.append(('ventas', 'el asiento de la venta no tiene las cuentas esperadas', [texto[:300]]))
            elif capturas:
                pg.screenshot(path=f'{capturas}/recorrido_venta_asiento.png')
        # D-108, D-109: con Almacenes activo, inventario inicial, orden de costo y vale de salida desde las pantallas
        if pg.locator('nav >> text=Almacén').count():
            cod = sufijo[:6].upper()
            pg.evaluate("""async (cod) => { const h = {'Content-Type': 'application/json', Authorization: 'Bearer ' + sessionStorage.getItem('nexia_token')};
                const r = await (await fetch('/api/maestros/rubros', {method: 'POST', headers: h, body: JSON.stringify({codigo: 'SU' + cod, nombre: 'Suministros',
                  afecta_almacen: true, cuenta_existencia: '241101', cuenta_consumo: '656101'})})).json();
                await fetch('/api/maestros/items', {method: 'POST', headers: h, body: JSON.stringify({codigo: 'PAP-' + cod, descripcion: 'Papel bond A4', tipo: 'otro',
                  unidad_base: 'NIU', rubro_id: r.id})});
                await fetch('/api/maestros/almacenes', {method: 'POST', headers: h, body: JSON.stringify({codigo: 'A' + cod, nombre: 'Almacén del recorrido'})}) }""", cod)
            pg.goto(f'{url}/#/ordenes'); pg.wait_for_timeout(1000)
            pg.click('button:has-text("Nueva orden o proyecto")'); pg.fill('label:has-text("Código") input', f'PRY-{cod}')
            pg.fill('label:has-text("Nombre") input', 'Proyecto del recorrido'); pg.click('button:has-text("Crear")'); pg.wait_for_timeout(1000)
            pg.goto(f'{url}/#/inventario-inicial'); pg.wait_for_timeout(1000)
            pg.locator('label:has-text("Almacén") select').select_option(f'A{cod}')
            pg.locator('label:has-text("Producto") select').select_option(label=f'PAP-{cod} · Papel bond A4')
            pg.fill('label:has-text("Cantidad") input', '10'); pg.fill('label:has-text("Valor total") input', '120.00')
            pg.click('button:has-text("Registrar")'); pg.wait_for_timeout(1500)
            if 'Inventario inicial registrado' not in pg.locator('main').inner_text():
                fallas.append(('almacen', 'no se registró el inventario inicial', pg.locator('.error').all_inner_texts()))
            pg.goto(f'{url}/#/vale-salida'); pg.wait_for_timeout(1000)
            pg.locator('label:has-text("Almacén") select').select_option(f'A{cod}')
            pg.locator('label:has-text("Orden o proyecto") select').select_option(label=f'PRY-{cod} · Proyecto del recorrido')
            pg.locator('label:has-text("Producto") select').select_option(label=f'PAP-{cod} · Papel bond A4')
            pg.fill('label:has-text("Cantidad") input', '3'); pg.click('button:has-text("Registrar")'); pg.wait_for_timeout(1500)
            texto = pg.locator('main').inner_text()
            if f'Costo cargado a PRY-{cod}: S/ 36.00' not in texto.replace('\n', ' '):
                fallas.append(('almacen', 'el vale de salida no cargó el costo a la orden', [texto[:300]] + pg.locator('.error').all_inner_texts()))
            else:
                pg.goto(f'{url}/#/ordenes'); pg.wait_for_timeout(1000); pg.click(f'text=PRY-{cod}'); pg.wait_for_timeout(1000)
                if capturas:
                    pg.screenshot(path=f'{capturas}/recorrido_orden_costo.png')
        # alta de proveedor con el padrón de SUNAT (D-095): el RUC 20131312955 debe estar cargado en el padrón de la base de prueba
        pg.goto(f'{url}/#/terceros'); pg.wait_for_timeout(700)
        pg.click('text=Nuevo tercero'); pg.fill('label:has-text("Número") input', '20131312955'); pg.wait_for_timeout(1200)
        aviso = pg.locator('.aviso').inner_text() if pg.locator('.aviso').count() else ''
        nombre = pg.locator('label:has-text("Nombre o razón social") input').input_value()
        if 'SUNAT' not in aviso or not nombre:
            fallas.append(('terceros', 'la consulta al padrón de SUNAT no completó la razón social', [aviso]))
        elif capturas:
            pg.screenshot(path=f'{capturas}/recorrido_tercero_sunat.png')
        pg.fill('label:has-text("Número") input', '20131312954'); pg.wait_for_timeout(600)
        pg.click('text=Guardar'); pg.wait_for_timeout(800)
        if 'dígito verificador' not in ' '.join(pg.locator('.error').all_inner_texts()):
            fallas.append(('terceros', 'no se rechazó un RUC con dígito verificador inválido', []))
        # P-50: un proveedor con RUC de baja y no habido (20100000009 debe estar en el padrón de prueba como BAJA DE OFICIO / NO HABIDO)
        pg.evaluate("""async () => { const t = sessionStorage.getItem('nexia_token');
            await fetch('/api/terceros', {method: 'POST', headers: {'Content-Type': 'application/json', Authorization: 'Bearer ' + t},
              body: JSON.stringify({tipo_documento: '6', numero_documento: '20100000009', nombre: 'Proveedor no habido', es_proveedor: true})}) }""")
        pg.goto(f'{url}/#/documento-contable'); pg.wait_for_timeout(900)
        pg.locator('select').nth(1).select_option(label='⚠ Proveedor no habido (20100000009)'); pg.wait_for_timeout(300)
        if 'NO HABIDO' not in ' '.join(pg.locator('.aviso.grave').all_inner_texts()):
            fallas.append(('documento-contable', 'no se avisó el proveedor no habido al elegirlo', []))
        elif capturas:
            pg.screenshot(path=f'{capturas}/recorrido_aviso_no_habido.png')
        # diferencia de cambio sin saldos en ME: no registra nada y lo dice
        pg.goto(f'{url}/#/diferencia-cambio'); pg.wait_for_timeout(700)
        pg.fill('label:has-text("TC compra") input', '3.8'); pg.fill('label:has-text("TC venta") input', '3.81')
        pg.click('text=Calcular y contabilizar'); pg.wait_for_timeout(1000)
        if 'No hay saldos en moneda extranjera' not in pg.locator('.contenido').inner_text():
            fallas.append(('diferencia-cambio', 'no se informó la ausencia de saldos en ME', pg.locator('.error').all_inner_texts()))
        b.close()
    print(f'{vistas} pantallas recorridas; rol {codigo} creado desde la interfaz; rechazo de permiso sensible mostrado; permiso revocado; usuario creado y rol quitado; rubro, ítem (alta y edición) y centro de costo desde la pantalla; diario en Excel y balance en PDF descargados; factura de compra registrada con su asiento; '
          f'documento por plantilla con asiento generado; diferencia de cambio sin saldos informada; alta de tercero con padrón SUNAT, RUC inválido rechazado, aviso de proveedor no habido, conciliación SIRE con borrador factura de venta con su asiento, inventario inicial y vale de salida a una orden de costo; fallas: {fallas or "ninguna"}')
    return 1 if fallas else 0


if __name__ == '__main__':
    sys.exit(main(*sys.argv[1:]))
