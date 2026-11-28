"""Arma DDL_FASE2_v0.25.sql = DDL v0.10 + migración 0003 (padrón reducido del RUC de SUNAT, D-095).

La migración 0017 es la fuente; este guion solo la anexa al DDL anterior con la cabecera de versión, para que el DDL
completo y la cadena de migraciones de Alembic sean el mismo esquema (lo verifica test_migraciones_equivalencia).
"""
import os

AQUI = os.path.dirname(os.path.abspath(__file__))
V24 = os.path.join(AQUI, '..', 'DDL_FASE2_v0.24.sql')
M3 = os.path.join(AQUI, '..', '..', '..', 'backend', 'migrations', 'sql', '0017_costos_mano_obra_cif.sql')
V25 = os.path.join(AQUI, '..', 'DDL_FASE2_v0.25.sql')

CABECERA = [
    '-- NEX.IA v2 · DDL · Fases 2 a 4 · v0.25',
    '-- v0.25 (migración 0017, D-119): Costos, mano de obra directa desde los cupones con cargas sociales y CIF por centros CIF repartido por minutos estándar con capacidad normal.',
]

if __name__ == '__main__':
    v24 = open(V24).read().split('\n')
    cuerpo = v24[:1] + CABECERA + v24[1:]
    with open(V25, 'w') as f:
        f.write('\n'.join(cuerpo) + open(M3).read())
    print('DDL_FASE2_v0.25.sql')
