"""Arma DDL_FASE2_v0.43.sql = DDL v0.10 + migración 0003 (padrón reducido del RUC de SUNAT, D-095).

La migración 0035 es la fuente; este guion solo la anexa al DDL anterior con la cabecera de versión, para que el DDL
completo y la cadena de migraciones de Alembic sean el mismo esquema (lo verifica test_migraciones_equivalencia).
"""
import os

AQUI = os.path.dirname(os.path.abspath(__file__))
V42 = os.path.join(AQUI, '..', 'DDL_FASE2_v0.42.sql')
M3 = os.path.join(AQUI, '..', '..', '..', 'backend', 'migrations', 'sql', '0035_planillas_liquidacion_completa.sql')
V43 = os.path.join(AQUI, '..', 'DDL_FASE2_v0.43.sql')

CABECERA = [
    '-- NEX.IA v2 · DDL · Fases 2 a 4 · v0.43',
    '-- v0.43 (migración 0035, D-139): Planillas: liquidación completa (indemnizaciones y retenciones), computable con variables y EPS.',
]

if __name__ == '__main__':
    v26 = open(V42).read().split('\n')
    cuerpo = v26[:1] + CABECERA + v26[1:]
    with open(V43, 'w') as f:
        f.write('\n'.join(cuerpo) + open(M3).read())
    print('DDL_FASE2_v0.43.sql')
