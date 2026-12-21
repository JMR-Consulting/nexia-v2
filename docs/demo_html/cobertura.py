"""Recorre las 122 pantallas de cada demo servida en http://localhost:8790 y cuenta consultas faltantes y errores (D-242)."""
import os, re, sys
from playwright.sync_api import sync_playwright
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'frontend', 'src', 'main.jsx')).read()
rutas = list(dict.fromkeys(r for r, _ in re.findall(r"\['([a-z0-9-]+)', '([^']+)'\]", src[:src.index('function ')])))
with sync_playwright() as p:
    b = p.chromium.launch()
    for demo in sys.argv[1].split(','):
        pg = b.new_page(viewport={'width': 1366, 'height': 860}); err = []
        pg.on('pageerror', lambda e: err.append(str(e)[:120]))
        pg.goto(f'http://localhost:8790/app.html?demo={demo}#/tablero'); pg.wait_for_timeout(1500)
        faltan, vistas = [], 0
        for r in rutas:
            pg.goto(f'http://localhost:8790/app.html#/{r}'); pg.wait_for_timeout(500)
            t = pg.inner_text('body')
            if 'no encontrada' in t or 'no contratado' in t.lower()[:0]:
                continue
            vistas += 1
            if 'no está incluida' in t:
                faltan.append(r)
        print(demo, 'pantallas', vistas, 'con consulta faltante', len(faltan), faltan[:12], 'errores JS', err[:3])
        pg.close()
    b.close()
