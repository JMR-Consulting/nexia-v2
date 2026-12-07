"""Arma DDL_FASE2_v0.81.sql = DDL v0.10 + migración 0003 (padrón reducido del RUC de SUNAT, D-095).

La migración 0060 es la fuente; este guion solo la anexa al DDL anterior con la cabecera de versión, para que el DDL
completo y la cadena de migraciones de Alembic sean el mismo esquema (lo verifica test_migraciones_equivalencia).
"""
import os

AQUI = os.path.dirname(os.path.abspath(__file__))
V80 = os.path.join(AQUI, '..', 'DDL_FASE2_v0.80.sql')
M3 = os.path.join(AQUI, '..', '..', '..', 'backend', 'migrations', 'sql', '0073_agro_campo_cosecha.sql')
V81 = os.path.join(AQUI, '..', 'DDL_FASE2_v0.81.sql')

CABECERA = [
    '-- NEX.IA v2 · DDL · Fases 2 a 4 · v0.81',
    '-- v0.81 (migración 0073, D-189): Agroexportación A.5, campo y cosecha propia (NIC 41).',
]

if __name__ == '__main__':
    v26 = open(V80).read().split('\n')
    cuerpo = v26[:1] + CABECERA + v26[1:]
    with open(V81, 'w') as f:
        f.write('\n'.join(cuerpo) + open(M3).read())
    print('DDL_FASE2_v0.81.sql')
