"""Arma DDL_FASE2_v0.77.sql = DDL v0.10 + migración 0003 (padrón reducido del RUC de SUNAT, D-095).

La migración 0060 es la fuente; este guion solo la anexa al DDL anterior con la cabecera de versión, para que el DDL
completo y la cadena de migraciones de Alembic sean el mismo esquema (lo verifica test_migraciones_equivalencia).
"""
import os

AQUI = os.path.dirname(os.path.abspath(__file__))
V76 = os.path.join(AQUI, '..', 'DDL_FASE2_v0.76.sql')
M3 = os.path.join(AQUI, '..', '..', '..', 'backend', 'migrations', 'sql', '0069_textil_segunda_visto_bueno.sql')
V77 = os.path.join(AQUI, '..', 'DDL_FASE2_v0.77.sql')

CABECERA = [
    '-- NEX.IA v2 · DDL · Fases 2 a 4 · v0.77',
    '-- v0.77 (migración 0069, D-183): Textil, segunda del teñido y visto bueno de calidad.',
]

if __name__ == '__main__':
    v26 = open(V76).read().split('\n')
    cuerpo = v26[:1] + CABECERA + v26[1:]
    with open(V77, 'w') as f:
        f.write('\n'.join(cuerpo) + open(M3).read())
    print('DDL_FASE2_v0.77.sql')
