"""Arma DDL_FASE2_v0.63.sql = DDL v0.10 + migración 0003 (padrón reducido del RUC de SUNAT, D-095).

La migración 0055 es la fuente; este guion solo la anexa al DDL anterior con la cabecera de versión, para que el DDL
completo y la cadena de migraciones de Alembic sean el mismo esquema (lo verifica test_migraciones_equivalencia).
"""
import os

AQUI = os.path.dirname(os.path.abspath(__file__))
V62 = os.path.join(AQUI, '..', 'DDL_FASE2_v0.62.sql')
M3 = os.path.join(AQUI, '..', '..', '..', 'backend', 'migrations', 'sql', '0055_manufactura_acabado.sql')
V63 = os.path.join(AQUI, '..', 'DDL_FASE2_v0.63.sql')

CABECERA = [
    '-- NEX.IA v2 · DDL · Fases 2 a 4 · v0.63',
    '-- v0.63 (migración 0055, D-165): Manufactura M.5, acabado con distribución por talla, empaque por cajas y saldos de primera.',
]

if __name__ == '__main__':
    v26 = open(V62).read().split('\n')
    cuerpo = v26[:1] + CABECERA + v26[1:]
    with open(V63, 'w') as f:
        f.write('\n'.join(cuerpo) + open(M3).read())
    print('DDL_FASE2_v0.63.sql')
