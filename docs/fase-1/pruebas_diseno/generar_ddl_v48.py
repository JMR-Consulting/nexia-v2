"""Arma DDL_FASE2_v0.48.sql = DDL v0.10 + migración 0003 (padrón reducido del RUC de SUNAT, D-095).

La migración 0040 es la fuente; este guion solo la anexa al DDL anterior con la cabecera de versión, para que el DDL
completo y la cadena de migraciones de Alembic sean el mismo esquema (lo verifica test_migraciones_equivalencia).
"""
import os

AQUI = os.path.dirname(os.path.abspath(__file__))
V47 = os.path.join(AQUI, '..', 'DDL_FASE2_v0.47.sql')
M3 = os.path.join(AQUI, '..', '..', '..', 'backend', 'migrations', 'sql', '0040_catalogo_comercial_exportacion.sql')
V48 = os.path.join(AQUI, '..', 'DDL_FASE2_v0.48.sql')

CABECERA = [
    '-- NEX.IA v2 · DDL · Fases 2 a 4 · v0.48',
    '-- v0.48 (migración 0040, D-144): Catálogo: Comercial y exportación en un solo módulo; control tributario dentro de Contabilidad.',
]

if __name__ == '__main__':
    v26 = open(V47).read().split('\n')
    cuerpo = v26[:1] + CABECERA + v26[1:]
    with open(V48, 'w') as f:
        f.write('\n'.join(cuerpo) + open(M3).read())
    print('DDL_FASE2_v0.48.sql')
