"""Tiempo hasta que cada pantalla pinta su tabla, con el año cargado."""
import json
import os
import time
from playwright.sync_api import sync_playwright
url = 'http://localhost:8770'
RUTAS = ['diario', 'asientos', 'mayor', 'balance', 'ventas', 'compras', 'por-cobrar', 'por-pagar', 'caja-bancos', 'control-cartera', 'expedientes']
out = []
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page(viewport={'width': 1366, 'height': 860})
    pg.goto(url); pg.wait_for_timeout(800)
    pg.fill('input[type=email]', 'vol@nexia.pe'); pg.fill('input[type=password]', os.environ['NEXIA_VOLUMEN_CLAVE']); pg.click('button:has-text("Ingresar")'); pg.wait_for_timeout(1500)
    for r in RUTAS:
        pg.goto(f'{url}/#/tablero'); pg.wait_for_timeout(500)
        t = time.perf_counter(); pg.goto(f'{url}/#/{r}')
        filas, previo, estable = 0, -1, 0
        while time.perf_counter() - t < 60:
            filas = pg.locator('table tbody tr').count()
            if filas and filas == previo:
                estable += 1
                if estable >= 2: break
            else:
                estable = 0
            previo = filas; pg.wait_for_timeout(150)
        seg = time.perf_counter() - t - (0.3 if filas else 0)
        out.append({'pantalla': r, 'filas_pintadas': filas, 'seg': round(seg, 2), }); print(out[-1], flush=True)
    b.close()
json.dump(out, open('pantallas.json', 'w'), indent=1)
