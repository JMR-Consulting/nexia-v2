"""Arma DDL_FASE2_v0.24.sql = DDL v0.10 + migración 0003 (padrón reducido del RUC de SUNAT, D-095).

La migración 0016 es la fuente; este guion solo la anexa al DDL anterior con la cabecera de versión, para que el DDL
completo y la cadena de migraciones de Alembic sean el mismo esquema (lo verifica test_migraciones_equivalencia).
"""
import os

AQUI = os.path.dirname(os.path.abspath(__file__))
V23 = os.path.join(AQUI, '..', 'DDL_FASE2_v0.23.sql')
M3 = os.path.join(AQUI, '..', '..', '..', 'backend', 'migrations', 'sql', '0016_seguridad_operativa.sql')
V24 = os.path.join(AQUI, '..', 'DDL_FASE2_v0.24.sql')

CABECERA = [
    '-- NEX.IA v2 · DDL · Fases 2 a 4 · v0.24',
    '-- v0.24 (migración 0016, D-118): seguridad operativa, límite de intentos de ingreso en la base y permiso de producción del taller.',
]

if __name__ == '__main__':
    v23 = open(V23).read().split('\n')
    cuerpo = v23[:1] + CABECERA + v23[1:]
    with open(V24, 'w') as f:
        f.write('\n'.join(cuerpo) + open(M3).read())
    print('DDL_FASE2_v0.24.sql')
