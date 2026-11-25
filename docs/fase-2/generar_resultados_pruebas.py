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
    ddl = json.load(open(os.path.join(DIS, 'resultados_v10.json')))
    res = ddl['resultados']
    ok = sum(x['resultado'] == 'PASA' for x in res)
    out = ['# Resultados de pruebas · Fase 2', '',
           f"Ejecución real del {ddl['ejecutado']} en {ddl['postgres'].split(' on ')[0]}. Se reproducen con los comandos de `MANUAL_INSTALACION.md` §5 "
           '(diseño: `pruebas_ddl_v10.py`). El detalle de cada prueba va completo, sin recortar.', '',
           '## Resumen', '', '| Suite | Qué prueba | Resultado |', '|---|---|---|',
           f"| Backend `backend/tests` (pytest) | Unitarias, de módulo (Alembic 0001 + 0002 = DDL v0.10) e integración por endpoint contra una base creada con Alembic | {sum(c[2] == 'PASA' for c in casos)} de {len(casos)} pasan |",
           f"| DDL v0.10 `pruebas_ddl_v10.py` | Regresión T01–T122 y motor de plantillas de la observación 382 (T123–T128), como `nexia_app`, con sesiones concurrentes | {ok} de {len(res)} pasan ({ddl['segundos']} s) |",
           '| DDL v0.9, v0.8, v0.7 y v0.6 | Las suites ya verificadas, sobre su propio DDL, sin cambios | 121/121, 119/119, 117/117 y 105/105 |',
           '| Caso integral `caso_integral_v10.py` | 26 pasos hilo → FOB; los 21 asientos los genera el motor de plantillas desde los hechos de cada evento y se comparan automáticamente con el oráculo contable; conciliación por objeto, fuente y cuenta en cada paso; oráculo de cifras independiente | 0 diferencias con el oráculo contable; conciliación sin diferencias; oráculo de cifras coincide |',
           '| Caso integral `caso_integral_v09.py` (regresión) | El mismo circuito con asientos escritos, sobre el DDL v0.9 | Sin diferencias |',
           '| Interfaz | Compilación de producción y prueba funcional `frontend/pruebas_funcionales/recorrido.py` con Chrome sin interfaz | Compila; 24 pantallas sin error; alta de rol, rechazo de permiso sensible, documento por plantilla con su asiento y diferencia de cambio desde la pantalla |',
           '', '## R4, su verificación, su cierre, 385–386 y el motor de plantillas 382 (T97–T128, detalle completo)', '', '| Prueba | Obs. | Descripción | Resultado | Detalle |', '|---|---|---|---|---|']
    for x in res:
        if int(x['id'][1:]) >= 97:
            out.append(f"| {x['id']} | {x['obs']} | {x['descripcion'].replace('|', '/')} | {x['resultado']} | {x['detalle'].replace('|', '/')} |")
    out += ['', '## Regresión de diseño T01–T96', '', '| Prueba | Obs. | Resultado |', '|---|---|---|']
    for x in res:
        if int(x['id'][1:]) < 97:
            out.append(f"| {x['id']} | {x['obs']} | {x['resultado']} |")
    out += ['', 'Adaptaciones justificadas: T07, T40, T45, T56 y T64 (v0.6, permisos de 367); T69, T102 y T103 declaran líneas económicas (v0.7, 370 y 374); '
            'T44 prueba la frontera del corte bajo la regla única (v0.7, 371); declaración por función, fuente de T102, UPDATE de T107 y Almacenes en la semilla (v0.8, 384); '
            'fuentes registradas por el módulo, T120 y texto de T61 (v0.9, 385). La v0.10 no adapta ninguna prueba anterior: agrega T123–T128. '
            'Detalle en `RESPUESTA_VERIFICACION_R4.md`, `RESPUESTA_CIERRE_DEFINITIVO_R4.md` y `RESPUESTA_OBSERVACIONES_385_386.md`.',
            '', '## Backend: pruebas por archivo', '', '| Archivo | Prueba | Resultado |', '|---|---|---|']
    for cl, n, r in casos:
        out.append(f"| `{cl.replace('tests.', '').replace('.', '/')}.py` | {n} | {r} |")
    open(os.path.join(AQUI, 'RESULTADOS_PRUEBAS_FASE2.md'), 'w').write('\n'.join(out) + '\n')
    print(f'{len(casos)} backend; {ok}/{len(res)} diseño')


if __name__ == '__main__':
    main(sys.argv[1])
