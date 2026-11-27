"""Arma DDL_FASE2_v0.16.sql = DDL v0.10 + migración 0003 (padrón reducido del RUC de SUNAT, D-095).

La migración 0008 es la fuente; este guion solo la anexa al DDL anterior con la cabecera de versión, para que el DDL
completo y la cadena de migraciones de Alembic sean el mismo esquema (lo verifica test_migraciones_equivalencia).
"""
import os

AQUI = os.path.dirname(os.path.abspath(__file__))
V15 = os.path.join(AQUI, '..', 'DDL_FASE2_v0.15.sql')
M3 = os.path.join(AQUI, '..', '..', '..', 'backend', 'migrations', 'sql', '0008_sire.sql')
V16 = os.path.join(AQUI, '..', 'DDL_FASE2_v0.16.sql')

CABECERA = [
    '-- NEX.IA v2 · DDL · Fases 2 y 3 · v0.16',
    '-- v0.16 (migración 0008, D-106): SUNAT SIRE: credenciales cifradas y propuesta RCE/RVIE cargada.',
]

if __name__ == '__main__':
    v15 = open(V15).read().split('\n')
    cuerpo = v15[:1] + CABECERA + v15[1:]
    with open(V16, 'w') as f:
        f.write('\n'.join(cuerpo) + open(M3).read())
    print('DDL_FASE2_v0.16.sql')
