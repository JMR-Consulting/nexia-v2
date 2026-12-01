"""Arma DDL_FASE2_v0.60.sql = DDL v0.10 + migración 0003 (padrón reducido del RUC de SUNAT, D-095).

La migración 0052 es la fuente; este guion solo la anexa al DDL anterior con la cabecera de versión, para que el DDL
completo y la cadena de migraciones de Alembic sean el mismo esquema (lo verifica test_migraciones_equivalencia).
"""
import os

AQUI = os.path.dirname(os.path.abspath(__file__))
V59 = os.path.join(AQUI, '..', 'DDL_FASE2_v0.59.sql')
M3 = os.path.join(AQUI, '..', '..', '..', 'backend', 'migrations', 'sql', '0052_manufactura_corte.sql')
V60 = os.path.join(AQUI, '..', 'DDL_FASE2_v0.60.sql')

CABECERA = [
    '-- NEX.IA v2 · DDL · Fases 2 a 4 · v0.60',
    '-- v0.60 (migración 0052, D-162): Manufactura M.3, orden de corte con tela por componente, atención del almacén, tendidos y mermas.',
]

if __name__ == '__main__':
    v26 = open(V59).read().split('\n')
    cuerpo = v26[:1] + CABECERA + v26[1:]
    with open(V60, 'w') as f:
        f.write('\n'.join(cuerpo) + open(M3).read())
    print('DDL_FASE2_v0.60.sql')
