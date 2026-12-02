"""Arma DDL_FASE2_v0.67.sql = DDL v0.10 + migración 0003 (padrón reducido del RUC de SUNAT, D-095).

La migración 0059 es la fuente; este guion solo la anexa al DDL anterior con la cabecera de versión, para que el DDL
completo y la cadena de migraciones de Alembic sean el mismo esquema (lo verifica test_migraciones_equivalencia).
"""
import os

AQUI = os.path.dirname(os.path.abspath(__file__))
V66 = os.path.join(AQUI, '..', 'DDL_FASE2_v0.66.sql')
M3 = os.path.join(AQUI, '..', '..', '..', 'backend', 'migrations', 'sql', '0059_comercial_cajas_listas.sql')
V67 = os.path.join(AQUI, '..', 'DDL_FASE2_v0.67.sql')

CABECERA = [
    '-- NEX.IA v2 · DDL · Fases 2 a 4 · v0.67',
    '-- v0.67 (migración 0059, D-170): cajas listas de Manufactura para el packing list de Comercial.',
]

if __name__ == '__main__':
    v26 = open(V66).read().split('\n')
    cuerpo = v26[:1] + CABECERA + v26[1:]
    with open(V67, 'w') as f:
        f.write('\n'.join(cuerpo) + open(M3).read())
    print('DDL_FASE2_v0.67.sql')
