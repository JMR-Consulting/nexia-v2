"""Arma DDL_FASE2_v0.13.sql = DDL v0.10 + migración 0003 (padrón reducido del RUC de SUNAT, D-095).

La migración 0005 es la fuente; este guion solo la anexa al DDL anterior con la cabecera de versión, para que el DDL
completo y la cadena de migraciones de Alembic sean el mismo esquema (lo verifica test_migraciones_equivalencia).
"""
import os

AQUI = os.path.dirname(os.path.abspath(__file__))
V12 = os.path.join(AQUI, '..', 'DDL_FASE2_v0.12.sql')
M3 = os.path.join(AQUI, '..', '..', '..', 'backend', 'migrations', 'sql', '0005_compras_base.sql')
V13 = os.path.join(AQUI, '..', 'DDL_FASE2_v0.13.sql')

CABECERA = [
    '-- NEX.IA v2 · DDL · Fases 2 y 3 · v0.13',
    '-- v0.13 (migración 0005, D-101): base de Compras: tasas tributarias, catálogos SUNAT, guarda de módulo, compra y compra_linea.',
]

if __name__ == '__main__':
    v12 = open(V12).read().split('\n')
    cuerpo = v12[:1] + CABECERA + v12[1:]
    with open(V13, 'w') as f:
        f.write('\n'.join(cuerpo) + open(M3).read())
    print('DDL_FASE2_v0.13.sql')
