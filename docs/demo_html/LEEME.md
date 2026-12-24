# Demostración de NEX.IA en HTML (D-242)

Página que se comparte con un enlace (ocho empresas desde el 24/12/2026, D-246) y no necesita servidor: la aplicación real (el mismo frontend) responde desde las respuestas grabadas de
las empresas de demostración. Se navega por todos los menús y se abren los registros; nada se guarda (solo lectura) y la fecha queda fija en
la de la grabación.

| Archivo | Qué hace |
|---|---|
| index.html | Portada: una tarjeta por empresa de demostración |
| demos.js | Lista de demos: clave, usuario, sector, edición y qué mostrar |
| demo.js | Reemplaza `fetch` para `/api/…`: responde desde `datos/<demo>.json`, devuelve «solo lectura» a todo registro y fija la fecha |
| grabar.py | Recorre las 122 pantallas de una empresa (y los primeros cinco registros de cada lista) y guarda cada respuesta GET |
| cobertura.py | Revisa que ninguna pantalla quede sin datos ni con errores |
| armar.py | Compila el frontend con rutas relativas, arma app.html y limpia los tokens |

Pasos: cargar las empresas (`scripts/demo_empresa.py`, `scripts/demo_sectores.py --sector todos`), levantar la API sobre esa base,
`python grabar.py <puerto> <correo> <clave> <demo> <salida>` por cada demo, `python armar.py <salida>`, servir la carpeta en el puerto
8790 y correr `python cobertura.py distribuidora,contable,…`; luego se publica la carpeta. Los datos grabados no van al repositorio.
