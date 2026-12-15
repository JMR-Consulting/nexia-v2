"""Prepara las imágenes de los manuales: quita el menú lateral y recorta la altura según «recorte» (fracción superior que se conserva).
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
        x0 = int(im.width * 0.185) if s['img'] != 'login' else 0
        alto = int(im.height * s.get('recorte', 1))
        im = im.crop((x0, 0, im.width, alto))
        im.save(f"/tmp/man/proc/{s['img']}.png")
        s['img_w'], s['img_h'] = im.size
json.dump(M, open('/tmp/man/contenido_proc.json', 'w'), ensure_ascii=False)
print('imágenes listas')
