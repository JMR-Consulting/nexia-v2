"""Arranque de prueba de NEX.IA v2 (Windows, Linux o macOS). Lo llama INICIAR_NEXIA.bat.

1. Pide la conexión a PostgreSQL 16 (servidor, puerto, usuario administrador y su clave; la clave no se guarda).
2. La primera vez crea la base nexia_demo y una empresa de prueba con su administrador (usted elige correo y clave).
3. Aplica las migraciones (Alembic), genera una clave nueva al azar para nexia_app en cada arranque y levanta la API.
4. Abre el navegador en http://localhost:8000. Para detener el sistema, cierre esta ventana o pulse Ctrl+C.

No usa datos simulados: todo lo que vea en pantalla es lo que usted registre.
"""
import datetime
import getpass
import os
import secrets
import subprocess
import sys
import threading
import time
import webbrowser
from urllib.parse import quote

import psycopg2
from psycopg2 import sql

RAIZ = os.path.dirname(os.path.abspath(__file__))
BACKEND = os.path.join(RAIZ, 'backend')
BD = 'nexia_demo'
PUERTO_WEB = 8000


def preguntar(texto, defecto):
    r = input(f'{texto} [{defecto}]: ').strip()
    return r or defecto



def ip_local():
    import socket
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as x:
            x.connect(('192.0.2.1', 9))   # no envía datos: solo elige la interfaz de la red local
            return x.getsockname()[0]
    except OSError:
        return 'IP-DE-ESTA-PC'


def mostrar_qr(texto):
    try:
        import qrcode
    except ImportError:
        subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', '--disable-pip-version-check', 'qrcode'], capture_output=True)
        try:
            import qrcode
        except ImportError:
            return
    q = qrcode.QRCode(border=2)
    q.add_data(texto)
    q.make(fit=True)
    q.print_ascii(out=sys.stdout, invert=True)


NUMPAD = {'R': '0', 'O': '1', 'P': '2', 'Q': '3', 'K': '4', 'L': '5', 'M': '6', 'G': '7', 'H': '8', 'I': '9'}


def leer_clave(texto):
    """Lee una clave sin mostrarla. En Windows descarta las teclas especiales (flechas, Inicio, Fin, F1…), que
    getpass entrega como un par '\x00'/'\xe0' + código y que terminaban dentro de la clave."""
    if os.name != 'nt' or not sys.stdin.isatty():
        return getpass.getpass(texto)
    import msvcrt
    print(texto, end='', flush=True)
    clave = []
    while True:
        ch = msvcrt.getwch()
        if ch in ('\r', '\n'):
            print()
            return ''.join(clave)
        if ch == '\x03':
            raise KeyboardInterrupt
        if ch == '\x00':
            # Teclado numérico con Bloq Num apagado: se toma el dígito que el usuario quiso escribir.
            d = NUMPAD.get(msvcrt.getwch())
            if d:
                clave.append(d)
            continue
        if ch == '\xe0':
            msvcrt.getwch()
            continue
        if ch == '\x08':
            if clave:
                clave.pop()
            continue
        if ch == '\x16':
            continue
        if ch.isprintable():
            clave.append(ch)


def clave_nueva(texto):
    while True:
        a = leer_clave(f'{texto} (mínimo 8 caracteres): ')
        if len(a) < 8:
            print('  Debe tener al menos 8 caracteres.'); continue
        if leer_clave('  Repítala: ') != a:
            print('  No coinciden.'); continue
        return a


def padron_sunat(c):
    """D-095: ofrece actualizar el padrón reducido del RUC de SUNAT si no se cargó hoy. Si falla, NEX.IA arranca igual."""
    from importar_padron_sunat import actualizar, padron_vigente
    fecha, registros = padron_vigente(c)
    c.rollback()
    hoy = datetime.date.today()
    if fecha == hoy:
        print(f'Padrón de SUNAT del día ({registros:,} contribuyentes).')
        return
    estado = f'última carga {fecha:%d/%m/%Y}' if fecha else 'aún no se ha cargado'
    if preguntar(f'\nPadrón de SUNAT para clientes y proveedores ({estado}). ¿Actualizarlo ahora? Tarda unos minutos (S/N)', 'S').strip().upper() != 'S':
        return
    try:
        actualizar(c)
    except (Exception, SystemExit) as e:
        c.rollback()
        print(f'  No se pudo actualizar el padrón ({e}). NEX.IA funciona igual; se ofrecerá de nuevo en el próximo arranque.')


def main():
    print('NEX.IA v2 · arranque de prueba\n')
    host = preguntar('Servidor PostgreSQL', 'localhost')
    puerto = preguntar('Puerto', '5432')
    usuario = preguntar('Usuario administrador de PostgreSQL', 'postgres')
    for intento in range(3):
        clave = leer_clave(f'Clave de {usuario}: ')
        base_admin = f'postgresql://{quote(usuario)}:{quote(clave)}@{host}:{puerto}'
        try:
            c = psycopg2.connect(base_admin + '/postgres')
            break
        except UnicodeDecodeError:
            # PostgreSQL en Windows responde en español (WIN1252) y psycopg2 no puede leer el mensaje: es la clave rechazada.
            print('  PostgreSQL rechazó la clave. Escríbala de nuevo (si tiene números, use la fila de arriba del teclado o active Bloq Num).')
        except psycopg2.OperationalError as e:
            texto = str(e)
            if 'password' in texto or 'contrase' in texto or 'autentifica' in texto:
                print('  PostgreSQL rechazó la clave. Escríbala de nuevo.')
            else:
                sys.exit(f'\nNo se pudo conectar a PostgreSQL en {host}:{puerto}. ¿Está instalado y encendido el servicio? Detalle: {texto}')
    else:
        sys.exit('\nTres intentos fallidos con la clave de PostgreSQL.')
    c.autocommit = True; k = c.cursor()
    k.execute('SHOW server_version_num'); version = int(k.fetchone()[0])
    if version < 160000:
        sys.exit(f'\nNEX.IA v2 necesita PostgreSQL 16 o superior (este servidor es {version // 10000}).')
    k.execute('SELECT 1 FROM pg_database WHERE datname = %s', (BD,))
    if not k.fetchone():
        print(f'\nCreando la base {BD}...')
        k.execute(sql.SQL('CREATE DATABASE {}').format(sql.Identifier(BD)))
    c.close()
    url_bd = f'{base_admin}/{BD}'
    print('Aplicando migraciones...')
    r = subprocess.run([sys.executable, '-m', 'alembic', 'upgrade', 'head'], cwd=BACKEND, env=dict(os.environ, NEXIA_MIGRACION_URL=url_bd),
                       capture_output=True, text=True)
    if r.returncode:
        sys.exit('\nFallaron las migraciones:\n' + r.stderr[-2000:])
    clave_app = secrets.token_hex(16)
    c = psycopg2.connect(url_bd); c.autocommit = True; k = c.cursor()
    k.execute(sql.SQL('ALTER ROLE nexia_app LOGIN PASSWORD {}').format(sql.Literal(clave_app)))
    k.execute('SELECT count(*) FROM empresa')
    if k.fetchone()[0] == 0:
        print('\nPrimera vez: se crea la empresa de prueba «Confecciones Demo S.A.C.» (RUC 20555555551).')
        correo = preguntar('Correo del administrador', 'admin@demo.pe')
        clave_admin = clave_nueva('Clave del administrador')
        correo_sup = preguntar('Correo del supervisor (aprueba operaciones sensibles)', 'supervisor@demo.pe')
        clave_sup = clave_nueva('Clave del supervisor')
        sys.path.insert(0, os.path.join(BACKEND, 'scripts'))
        from configurar_empresa import configurar
        c.autocommit = False
        configurar(c, '20555555551', 'Confecciones Demo S.A.C.', correo, clave_admin, 'Administrador', correo_sup, clave_sup, 'contable')
        c.commit()
        print('Empresa creada.')
    # v0.10: completa la configuración contable de las empresas ya creadas (tipo DP, plantillas iniciales, cuentas monetarias)
    sys.path.insert(0, os.path.join(BACKEND, 'scripts'))
    from configurar_empresa import completar
    c.autocommit = False
    k = c.cursor(); k.execute('SELECT id FROM empresa')
    for (eid,) in k.fetchall():
        completar(c, eid)
    c.commit()
    # D-108: la empresa de prueba puede probar el kárdex y los costos por orden con el módulo Almacenes (se pregunta una sola vez)
    k.execute("""SELECT e.id, m.edicion, m.fecha_corte, lower(m.vigencia) FROM empresa e JOIN modulo_empresa m ON m.empresa_id = e.id AND m.modulo = 'contabilidad'
                 WHERE e.ruc = '20555555551' AND NOT EXISTS (SELECT 1 FROM modulo_empresa a WHERE a.empresa_id = e.id AND a.modulo = 'almacenes')""")
    demo = k.fetchone()
    if demo and preguntar('\n¿Activar el módulo Almacenes (kárdex y costos por orden) en la empresa de prueba? (S/N)', 'S').strip().upper() == 'S':
        k.execute("""INSERT INTO modulo_empresa (empresa_id, modulo, edicion, estado, fecha_corte, vigencia)
                     VALUES (%s, 'almacenes', %s, 'activo', %s, daterange(%s, NULL))""", demo)
        c.commit()
        print('  Almacenes activo: aparece «Almacén» en el menú.')
    # D-113: y el módulo Confección para probar los maestros del taller (se pregunta una sola vez)
    k.execute("""SELECT e.id, m.fecha_corte, lower(m.vigencia) FROM empresa e JOIN modulo_empresa m ON m.empresa_id = e.id AND m.modulo = 'contabilidad'
                 WHERE e.ruc = '20555555551' AND NOT EXISTS (SELECT 1 FROM modulo_empresa a WHERE a.empresa_id = e.id AND a.modulo = 'confeccion')""")
    demo = k.fetchone()
    if demo and preguntar('\n¿Activar el módulo Confección (taller: modelos, operaciones, operarios) en la empresa de prueba? (S/N)', 'S').strip().upper() == 'S':
        k.execute("""INSERT INTO modulo_empresa (empresa_id, modulo, edicion, estado, fecha_corte, vigencia)
                     VALUES (%s, 'confeccion', 'confeccion', 'activo', %s, daterange(%s, NULL))""", demo)
        c.commit()
        print('  Confección activo: aparece «Taller» en el menú.')
    padron_sunat(c)
    c.close()
    # D-106: llave local que cifra las credenciales SIRE; se crea una vez y queda solo en esta PC (no se copia ni se versiona)
    archivo_llave = os.path.join(RAIZ, '.clave_cifrado')
    if not os.path.exists(archivo_llave):
        with open(archivo_llave, 'w') as f:
            f.write(secrets.token_hex(24))
    with open(archivo_llave) as f:
        llave = f.read().strip()
    entorno = dict(os.environ, NEXIA_CLAVE_CIFRADO=llave, NEXIA_DATABASE_URL=f'postgresql+psycopg2://nexia_app:{clave_app}@{host}:{puerto}/{BD}',
                   NEXIA_FRONTEND_DIST=os.path.join(RAIZ, 'frontend', 'dist'), NEXIA_ENTORNO='prueba')
    escucha = '0.0.0.0'
    direccion = f'http://{ip_local()}:{PUERTO_WEB}'
    print(f'\nNEX.IA v2 en http://localhost:{PUERTO_WEB}  (cierre esta ventana o pulse Ctrl+C para detenerlo)')
    print(f'\nDesde el celular (mismo Wi-Fi que esta PC): escanee el código o abra {direccion}\n')
    mostrar_qr(direccion)
    print('Si Windows pregunta por el Firewall, marque solo "Redes privadas" y pulse Permitir.\n')
    threading.Timer(3, lambda: webbrowser.open(f'http://localhost:{PUERTO_WEB}')).start()
    try:
        r = subprocess.run([sys.executable, '-m', 'uvicorn', 'app.main:app', '--host', escucha, '--port', str(PUERTO_WEB)], cwd=BACKEND, env=entorno)
        if r.returncode:
            print(f'\nEl servidor se detuvo con error (código {r.returncode}). Copie el texto de arriba o envíe una captura de esta ventana.')
    except KeyboardInterrupt:
        pass


if __name__ == '__main__':
    try:
        main()
    except (KeyboardInterrupt, SystemExit):
        raise
    except Exception:
        import traceback
        detalle = traceback.format_exc()
        if 'dsn' in detalle:
            detalle = detalle.split('psycopg2.ProgrammingError')[0] + 'psycopg2.ProgrammingError: datos de conexión no válidos (detalle omitido para no mostrar la clave)\n'
        print('\nNEX.IA no pudo arrancar. Detalle del error (también guardado en arranque_error.txt):\n')
        print(detalle)
        with open(os.path.join(RAIZ, 'arranque_error.txt'), 'w', encoding='utf-8') as f:
            f.write(detalle)
        sys.exit(1)
