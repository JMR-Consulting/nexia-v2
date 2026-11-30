"""Arma DDL_FASE2_v0.47.sql = DDL v0.10 + migración 0003 (padrón reducido del RUC de SUNAT, D-095).

La migración 0039 es la fuente; este guion solo la anexa al DDL anterior con la cabecera de versión, para que el DDL
completo y la cadena de migraciones de Alembic sean el mismo esquema (lo verifica test_migraciones_equivalencia).
"""
import os

AQUI = os.path.dirname(os.path.abspath(__file__))
V46 = os.path.join(AQUI, '..', 'DDL_FASE2_v0.46.sql')
M3 = os.path.join(AQUI, '..', '..', '..', 'backend', 'migrations', 'sql', '0039_confeccion_especificacion.sql')
V47 = os.path.join(AQUI, '..', 'DDL_FASE2_v0.47.sql')

CABECERA = [
    '-- NEX.IA v2 · DDL · Fases 2 a 4 · v0.47',
    '-- v0.47 (migración 0039, D-143): Confección 4.3b: OC del cliente y hoja de especificaciones.',
]

if __name__ == '__main__':
    v26 = open(V46).read().split('\n')
    cuerpo = v26[:1] + CABECERA + v26[1:]
    with open(V47, 'w') as f:
        f.write('\n'.join(cuerpo) + open(M3).read())
    print('DDL_FASE2_v0.47.sql')
