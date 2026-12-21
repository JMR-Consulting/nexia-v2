"""Graba las respuestas GET de la API de una empresa de demostración recorriendo todas las pantallas del menú (D-242).
Uso: python grabar.py <puerto> <correo> <clave> <clave_demo> [carpeta_salida]"""
import json, os, re, sys, time
from urllib.parse import urlparse, parse_qsl, urlencode
from playwright.sync_api import sync_playwright
puerto, correo, clave, clavedemo = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4]
url = f'http://localhost:{puerto}'
AQUI = os.path.dirname(os.path.abspath(__file__))
SALIDA = sys.argv[5] if len(sys.argv) > 5 else os.path.join(AQUI, 'salida')
os.makedirs(os.path.join(SALIDA, 'datos'), exist_ok=True)
src = open(os.path.join(AQUI, '..', '..', 'frontend', 'src', 'main.jsx')).read()
rutas = list(dict.fromkeys(r for r, _ in re.findall(r"\['([a-z0-9-]+)', '([^']+)'\]", src[:src.index('function ')])))
previo = os.path.join(SALIDA, 'datos', f'{clavedemo}.json')
datos = json.load(open(previo))['respuestas'] if os.path.exists(previo) else {}
def clave_de(metodo, u):
    p = urlparse(u)
    q = urlencode(sorted(parse_qsl(p.query)))
    return f"{metodo} {p.path}" + (f"?{q}" if q else '')
def al_responder(r):
    if '/api/' not in r.url:
        return
    m = r.request.method
    if m != 'GET' and not r.url.endswith('/api/auth/login'):
        return
    try:
        cuerpo = r.json()
    except Exception:
        return
    k = clave_de(m, r.url)
    if k not in datos or r.status < 400:
        datos[k] = {'estado': r.status, 'cuerpo': cuerpo}
with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={'width': 1366, 'height': 860})
    pg.on('response', al_responder)
    pg.goto(url); pg.wait_for_timeout(800)
    pg.fill('input[type=email]', correo); pg.fill('input[type=password]', clave); pg.click('button:has-text("Ingresar")'); pg.wait_for_timeout(2000)
    for r in rutas:
        try:
            pg.goto(f'{url}/#/{r}'); pg.wait_for_timeout(1100)
            if 'no encontrada' in pg.content():
                continue
            n = min(pg.locator('table tbody tr').count(), 5)
            for k in range(n):
                if k:
                    pg.goto(f'{url}/#/{r}'); pg.wait_for_timeout(900)
                filas = pg.locator('table tbody tr')
                if filas.count() <= k:
                    break
                filas.nth(k).click(timeout=1500); pg.wait_for_timeout(900)
        except Exception as e:
            print('ruta', r, str(e)[:80])
    b.close()
json.dump({'correo': correo, 'grabado': time.strftime('%Y-%m-%dT%H:%M:%S'), 'respuestas': datos}, open(previo, 'w'), ensure_ascii=False)
print(clavedemo, len(datos), 'respuestas')
