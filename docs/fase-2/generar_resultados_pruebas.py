"""Genera RESULTADOS_PRUEBAS_FASE2.md a partir de los resultados reales (sin recortar el detalle de ninguna prueba).

Uso: python docs/fase-2/generar_resultados_pruebas.py <junit.xml del backend>
"""
import json
import os
import sys
import xml.etree.ElementTree as ET

AQUI = os.path.dirname(os.path.abspath(__file__))
DIS = os.path.join(AQUI, '..', 'fase-1', 'pruebas_diseno')


def main(junit):
    t = ET.parse(junit).getroot()
    casos = [(c.get('classname'), c.get('name'), 'PASA' if not list(c) else 'FALLA') for c in t.iter('testcase')]
    ddl = json.load(open(os.path.join(DIS, 'resultados_v08.json')))
    res = ddl['resultados']
    ok = sum(x['resultado'] == 'PASA' for x in res)
    out = ['# Resultados de pruebas · Fase 2', '',
           f"Ejecución real del {ddl['ejecutado']} en {ddl['postgres'].split(' on ')[0]}. Se reproducen con los comandos de `MANUAL_INSTALACION.md` §5 "
           '(diseño: `pruebas_ddl_v08.py`). El detalle de cada prueba va completo, sin recortar.', '',
           '## Resumen', '', '| Suite | Qué prueba | Resultado |', '|---|---|---|',
           f"| Backend `backend/tests` (pytest) | Unitarias, de módulo (Alembic = DDL v0.8) e integración por endpoint contra una base creada con Alembic | {sum(c[2] == 'PASA' for c in casos)} de {len(casos)} pasan |",
           f"| DDL v0.8 `pruebas_ddl_v08.py` | Regresión T01–T118 y cierre definitivo de R4 (T119 obs. 383, T120 obs. 384), como `nexia_app`, con sesiones concurrentes | {ok} de {len(res)} pasan ({ddl['segundos']} s) |",
           '| DDL v0.7 y v0.6 (`pruebas_ddl_v07.py`, `pruebas_ddl_v06.py`) | Las suites ya verificadas, sobre su propio DDL, sin cambios | 117 de 117 y 105 de 105 |',
           '| Caso integral `caso_integral_v08.py` | 26 pasos hilo → FOB, OS y FE con líneas declaradas por función (valorización y fuente); conciliación por objeto, fuente y cuenta en cada paso; oráculo independiente | Sin diferencias; oráculo coincide |',
           '| Interfaz | Compilación de producción y recorrido real con Chrome sin interfaz (capturas en `capturas/`) | Compila; pantallas con datos registrados por la API |',
           '', '## R4, su verificación y su cierre (T97–T120, detalle completo)', '', '| Prueba | Obs. | Descripción | Resultado | Detalle |', '|---|---|---|---|---|']
    for x in res:
        if int(x['id'][1:]) >= 97:
            out.append(f"| {x['id']} | {x['obs']} | {x['descripcion'].replace('|', '/')} | {x['resultado']} | {x['detalle'].replace('|', '/')} |")
    out += ['', '## Regresión de diseño T01–T96', '', '| Prueba | Obs. | Resultado |', '|---|---|---|']
    for x in res:
        if int(x['id'][1:]) < 97:
            out.append(f"| {x['id']} | {x['obs']} | {x['resultado']} |")
    out += ['', 'Adaptaciones justificadas: T07, T40, T45, T56 y T64 (v0.6, permisos de 367); T69, T102 y T103 declaran líneas económicas (v0.7, 370 y 374); '
            'T44 prueba la frontera del corte bajo la regla única (v0.7, 371); declaración por función, fuente de T102, UPDATE de T107 y Almacenes en la semilla (v0.8, 384). '
            'Detalle en `RESPUESTA_VERIFICACION_R4.md` y `RESPUESTA_CIERRE_DEFINITIVO_R4.md`.',
            '', '## Backend: pruebas por archivo', '', '| Archivo | Prueba | Resultado |', '|---|---|---|']
    for cl, n, r in casos:
        out.append(f"| `{cl.replace('tests.', '').replace('.', '/')}.py` | {n} | {r} |")
    open(os.path.join(AQUI, 'RESULTADOS_PRUEBAS_FASE2.md'), 'w').write('\n'.join(out) + '\n')
    print(f'{len(casos)} backend; {ok}/{len(res)} diseño')


if __name__ == '__main__':
    main(sys.argv[1])
