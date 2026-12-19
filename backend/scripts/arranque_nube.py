"""Arranque de NEX.IA v2 en un servidor en la nube (Railway u otro que ejecute la imagen Docker).

En cada arranque:
1. Espera la base, aplica las migraciones (Alembic) con el usuario dueño y habilita nexia_app con NEXIA_APP_CLAVE.
2. La primera vez crea la empresa inicial con las variables NEXIA_EMPRESA_* y NEXIA_ADMIN_* (luego pueden borrarse).
3. Completa la configuración contable de todas las empresas (tipo DP, plantillas, cuentas monetarias).
4. Levanta la API y la interfaz; en segundo plano mantiene el padrón de SUNAT del día (D-095).

Variables (se definen en el panel del servidor, nunca en el repositorio):
  DATABASE_URL o NEXIA_MIGRACION_URL   usuario dueño de la base (en Railway: ${{Postgres.DATABASE_URL}})
  NEXIA_APP_CLAVE                      clave del rol nexia_app (al azar, 32 caracteres o más)
  NEXIA_EMPRESA_RUC, NEXIA_EMPRESA_RAZON, NEXIA_ADMIN_CORREO, NEXIA_ADMIN_CLAVE   solo para el primer arranque
  NEXIA_SUPERVISOR_CORREO, NEXIA_SUPERVISOR_CLAVE, NEXIA_EDICION                  opcionales
  PORT                                 puerto que asigna el servidor (8000 si no se da)
Sin URL del dueño solo levanta la API (como el servicio api de docker-compose).
"""
import datetime
import os
import signal
import subprocess
import sys
import threading
import time
from urllib.parse import quote, urlsplit, urlunsplit

import psycopg2
from psycopg2 import sql

AQUI = os.path.dirname(os.path.abspath(__file__))
BACKEND = os.path.dirname(AQUI)
sys.path.insert(0, AQUI)
sys.path.insert(0, BACKEND)
LIMA = datetime.timezone(datetime.timedelta(hours=-5))


def log(texto):
    print(f'[arranque] {texto}', flush=True)


def url_dueno() -> str | None:
    url = os.environ.get('NEXIA_MIGRACION_URL') or os.environ.get('DATABASE_URL')
    return url.replace('postgresql+psycopg2://', 'postgresql://').replace('postgres://', 'postgresql://', 1) if url else None


def url_app(dueno: str, clave: str) -> str:
    p = urlsplit(dueno)
    puerto = f':{p.port}' if p.port else ''
    return urlunsplit(('postgresql+psycopg2', f'nexia_app:{quote(clave, safe="")}@{p.hostname}{puerto}', p.path, p.query, ''))


def esperar_base(url: str, segundos: int = 90):
    limite = time.monotonic() + segundos
    while True:
        try:
            psycopg2.connect(url, connect_timeout=5).close()
            return
        except psycopg2.OperationalError as e:
            if time.monotonic() > limite:
                sys.exit(f'[arranque] la base no responde: {str(e).splitlines()[0]}')
            log('esperando la base...')
            time.sleep(3)


def preparar(url: str, clave_app: str):
    log('aplicando migraciones')
    r = subprocess.run([sys.executable, '-m', 'alembic', 'upgrade', 'head'], cwd=BACKEND, env=dict(os.environ, NEXIA_MIGRACION_URL=url))
    if r.returncode:
        sys.exit('[arranque] fallaron las migraciones')
    from configurar_empresa import completar, configurar
    from app.comun.ruc import ruc_valido
    c = psycopg2.connect(url)
    k = c.cursor()
    k.execute(sql.SQL('ALTER ROLE nexia_app LOGIN PASSWORD {}').format(sql.Literal(clave_app)))
    k.execute('SELECT count(*) FROM empresa')
    if k.fetchone()[0] == 0:
        faltan = [v for v in ('NEXIA_EMPRESA_RUC', 'NEXIA_EMPRESA_RAZON', 'NEXIA_ADMIN_CORREO', 'NEXIA_ADMIN_CLAVE') if not os.environ.get(v)]
        if faltan:
            sys.exit(f'[arranque] primer arranque sin empresa: defina {", ".join(faltan)}')
        e = os.environ
        if not ruc_valido(e['NEXIA_EMPRESA_RUC']):
            sys.exit('[arranque] NEXIA_EMPRESA_RUC no cumple el dígito verificador de SUNAT')
        if len(e['NEXIA_ADMIN_CLAVE']) < 10:
            sys.exit('[arranque] NEXIA_ADMIN_CLAVE debe tener al menos 10 caracteres')
        configurar(c, e['NEXIA_EMPRESA_RUC'], e['NEXIA_EMPRESA_RAZON'], e['NEXIA_ADMIN_CORREO'], e['NEXIA_ADMIN_CLAVE'], 'Administrador',
                   e.get('NEXIA_SUPERVISOR_CORREO') or None, e.get('NEXIA_SUPERVISOR_CLAVE') or None, e.get('NEXIA_EDICION', 'contable'),
                   es_estudio=e.get('NEXIA_ES_ESTUDIO', '').lower() in ('1', 'si', 'sí', 'true'))
        log(f'empresa {e["NEXIA_EMPRESA_RUC"]} creada; ya puede borrar NEXIA_ADMIN_CLAVE y NEXIA_SUPERVISOR_CLAVE del panel')
    k.execute('SELECT id FROM empresa')
    for (eid,) in k.fetchall():
        completar(c, eid)
    c.commit()
    c.close()


def padron_diario(url: str, parar: threading.Event):
    """Carga el padrón de SUNAT si no es del día (hora de Lima); revisa cada hora. Un fallo solo se registra."""
    from importar_padron_sunat import actualizar, padron_vigente
    while not parar.is_set():
        try:
            c = psycopg2.connect(url)
            try:
                fecha, _ = padron_vigente(c)
                c.rollback()
                if fecha != datetime.datetime.now(LIMA).date():
                    actualizar(c, avance=lambda t: log(f'padrón SUNAT: {t.strip()}'))
            finally:
                c.close()
        except (Exception, SystemExit) as e:
            log(f'padrón SUNAT no actualizado: {e}')
        parar.wait(3600)


def main():
    puerto = os.environ.get('PORT', '8000')
    entorno = dict(os.environ)
    dueno = url_dueno()
    parar = threading.Event()
    if dueno:
        clave_app = os.environ.get('NEXIA_APP_CLAVE', '')
        if len(clave_app) < 20:
            sys.exit('[arranque] defina NEXIA_APP_CLAVE (20 caracteres o más)')
        esperar_base(dueno)
        preparar(dueno, clave_app)
        entorno['NEXIA_DATABASE_URL'] = url_app(dueno, clave_app)
        for v in ('DATABASE_URL', 'NEXIA_MIGRACION_URL', 'NEXIA_ADMIN_CLAVE', 'NEXIA_SUPERVISOR_CLAVE'):
            entorno.pop(v, None)                       # la API no recibe credenciales de dueño ni claves iniciales
        if os.environ.get('NEXIA_PADRON_SUNAT', 'si') != 'no':
            threading.Thread(target=padron_diario, args=(dueno, parar), daemon=True).start()
    log(f'NEX.IA en el puerto {puerto}')
    api = subprocess.Popen([sys.executable, '-m', 'uvicorn', 'app.main:app', '--host', '0.0.0.0', '--port', puerto,
                            '--proxy-headers', '--forwarded-allow-ips', '*', '--no-server-header'], cwd=BACKEND, env=entorno)

    def detener(*_):
        parar.set()
        api.terminate()
    signal.signal(signal.SIGTERM, detener)
    signal.signal(signal.SIGINT, detener)
    sys.exit(api.wait())


if __name__ == '__main__':
    main()
