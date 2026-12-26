"""Prepara las imágenes de los manuales: quita el menú lateral y recorta la altura entre «desde» y «recorte» (fracciones de la altura; por defecto 0 y 1).
Lee /tmp/man/contenido.json y /tmp/man/img; escribe /tmp/man/proc y /tmp/man/contenido_proc.json para construir.js."""
import json
import os

from PIL import Image


M = json.load(open('/tmp/man/contenido.json'))
os.makedirs('/tmp/man/proc', exist_ok=True)
for m in M:
    for s in m['secciones']:
        if 'img' not in s:
            continue
        origen = f"/tmp/man/img/{s['img'].replace('/', '_')}.png"
        if not os.path.exists(origen):
            raise SystemExit(f"falta el pantallazo {origen}")
        im = Image.open(origen)
        x0 = int(im.width * 0.185) if s['img'] != 'login' and not s['img'].endswith('_movil') else 0   # pantallazo de celular: sin menú lateral
        y0, alto = int(im.height * s.get('desde', 0)), int(im.height * s.get('recorte', 1))
        im = im.crop((x0, y0, im.width, alto))
        nombre = s['img'] + (f"_{int(s['desde'] * 100)}" if s.get('desde') else '')
        im.save(f'/tmp/man/proc/{nombre}.png')
        s['img_proc'] = nombre
        s['img_w'], s['img_h'] = im.size
json.dump(M, open('/tmp/man/contenido_proc.json', 'w'), ensure_ascii=False)
print('imágenes listas')
