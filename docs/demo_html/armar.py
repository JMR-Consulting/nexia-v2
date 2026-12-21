"""Arma la demostración en HTML (D-242): compila el frontend con rutas relativas, inyecta demo.js (respuestas grabadas, solo lectura, fecha fija)
y la portada, y limpia los tokens de las grabaciones. Uso: python armar.py [carpeta_salida]; luego se publica la carpeta entera."""
import glob, json, os, shutil, subprocess, sys

AQUI = os.path.dirname(os.path.abspath(__file__))
SALIDA = sys.argv[1] if len(sys.argv) > 1 else os.path.join(AQUI, 'salida')
FRONT = os.path.join(AQUI, '..', '..', 'frontend')
compilado = os.path.join(SALIDA, '_compilado')
subprocess.run(['npx', 'vite', 'build', '--base', './', '--outDir', compilado, '--emptyOutDir'], cwd=FRONT, check=True)
shutil.rmtree(os.path.join(SALIDA, 'assets'), ignore_errors=True)
shutil.copytree(os.path.join(compilado, 'assets'), os.path.join(SALIDA, 'assets'))
html = open(os.path.join(compilado, 'index.html')).read()
html = html.replace('<title>NEX.IA v2</title>', '<title>NEX.IA · Demostración</title>\n    <script src="demos.js"></script>\n    <script src="demo.js"></script>')
html = html.replace('<div id="raiz"></div>', '<div id="raiz"></div>\n    <a href="index.html" style="position:fixed;left:10px;bottom:34px;z-index:999;background:#d9a21b;color:#1a1405;'
                    'font:600 13px system-ui;padding:7px 12px;border-radius:6px;text-decoration:none;box-shadow:0 2px 8px rgba(0,0,0,.2)">Demostración · elegir otra empresa</a>')
open(os.path.join(SALIDA, 'app.html'), 'w').write(html)
for f in ('index.html', 'demo.js', 'demos.js'):
    shutil.copy(os.path.join(AQUI, f), SALIDA)
shutil.rmtree(compilado)
for f in glob.glob(os.path.join(SALIDA, 'datos', '*.json')):
    d = json.load(open(f))
    r = d['respuestas'].get('POST /api/auth/login')
    if r and isinstance(r['cuerpo'], dict) and 'token' in r['cuerpo']:
        r['cuerpo']['token'] = 'demo'
    json.dump(d, open(f, 'w'), ensure_ascii=False, separators=(',', ':'))
print('demostración armada en', SALIDA)
