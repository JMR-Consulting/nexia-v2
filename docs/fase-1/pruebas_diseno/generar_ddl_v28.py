"""Arma DDL_FASE2_v0.28.sql = DDL v0.10 + migración 0003 (padrón reducido del RUC de SUNAT, D-095).

La migración 0020 es la fuente; este guion solo la anexa al DDL anterior con la cabecera de versión, para que el DDL
completo y la cadena de migraciones de Alembic sean el mismo esquema (lo verifica test_migraciones_equivalencia).
"""
import os

AQUI = os.path.dirname(os.path.abspath(__file__))
V27 = os.path.join(AQUI, '..', 'DDL_FASE2_v0.27.sql')
M3 = os.path.join(AQUI, '..', '..', '..', 'backend', 'migrations', 'sql', '0020_confeccion_auditoria_salida.sql')
V28 = os.path.join(AQUI, '..', 'DDL_FASE2_v0.28.sql')

CABECERA = [
    '-- NEX.IA v2 · DDL · Fases 2 a 4 · v0.28',
    '-- v0.28 (migración 0020, D-122): NEXIA Confección, auditoría del cliente con sus defectos a cargo del costurero, salida de prendas (GSC) y vínculo con la factura de Ventas.',
]

if __name__ == '__main__':
    v26 = open(V27).read().split('\n')
    cuerpo = v26[:1] + CABECERA + v26[1:]
    with open(V28, 'w') as f:
        f.write('\n'.join(cuerpo) + open(M3).read())
    print('DDL_FASE2_v0.28.sql')
