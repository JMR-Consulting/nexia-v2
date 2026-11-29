"""Arma DDL_FASE2_v0.31.sql = DDL v0.10 + migración 0003 (padrón reducido del RUC de SUNAT, D-095).

La migración 0023 es la fuente; este guion solo la anexa al DDL anterior con la cabecera de versión, para que el DDL
completo y la cadena de migraciones de Alembic sean el mismo esquema (lo verifica test_migraciones_equivalencia).
"""
import os

AQUI = os.path.dirname(os.path.abspath(__file__))
V30 = os.path.join(AQUI, '..', 'DDL_FASE2_v0.30.sql')
M3 = os.path.join(AQUI, '..', '..', '..', 'backend', 'migrations', 'sql', '0023_confeccion_cierre_orden.sql')
V31 = os.path.join(AQUI, '..', 'DDL_FASE2_v0.31.sql')

CABECERA = [
    '-- NEX.IA v2 · DDL · Fases 2 a 4 · v0.31',
    '-- v0.31 (migración 0023, D-125): NEXIA Confección, cierre de la orden con su costeo final (costo real por componente, ingreso, presupuesto).',
]

if __name__ == '__main__':
    v26 = open(V30).read().split('\n')
    cuerpo = v26[:1] + CABECERA + v26[1:]
    with open(V31, 'w') as f:
        f.write('\n'.join(cuerpo) + open(M3).read())
    print('DDL_FASE2_v0.31.sql')
