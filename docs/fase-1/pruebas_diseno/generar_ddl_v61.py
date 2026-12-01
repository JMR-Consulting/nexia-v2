"""Arma DDL_FASE2_v0.61.sql = DDL v0.10 + migración 0003 (padrón reducido del RUC de SUNAT, D-095).

La migración 0053 es la fuente; este guion solo la anexa al DDL anterior con la cabecera de versión, para que el DDL
completo y la cadena de migraciones de Alembic sean el mismo esquema (lo verifica test_migraciones_equivalencia).
"""
import os

AQUI = os.path.dirname(os.path.abspath(__file__))
V60 = os.path.join(AQUI, '..', 'DDL_FASE2_v0.60.sql')
M3 = os.path.join(AQUI, '..', '..', '..', 'backend', 'migrations', 'sql', '0053_manufactura_liquidacion.sql')
V61 = os.path.join(AQUI, '..', 'DDL_FASE2_v0.61.sql')

CABECERA = [
    '-- NEX.IA v2 · DDL · Fases 2 a 4 · v0.61',
    '-- v0.61 (migración 0053, D-163): Manufactura M.2b, minutos por colaborador y liquidación de la OP con ingreso a producto terminado.',
]

if __name__ == '__main__':
    v26 = open(V60).read().split('\n')
    cuerpo = v26[:1] + CABECERA + v26[1:]
    with open(V61, 'w') as f:
        f.write('\n'.join(cuerpo) + open(M3).read())
    print('DDL_FASE2_v0.61.sql')
