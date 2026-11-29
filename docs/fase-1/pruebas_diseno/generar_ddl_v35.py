"""Arma DDL_FASE2_v0.35.sql = DDL v0.10 + migración 0003 (padrón reducido del RUC de SUNAT, D-095).

La migración 0027 es la fuente; este guion solo la anexa al DDL anterior con la cabecera de versión, para que el DDL
completo y la cadena de migraciones de Alembic sean el mismo esquema (lo verifica test_migraciones_equivalencia).
"""
import os

AQUI = os.path.dirname(os.path.abspath(__file__))
V34 = os.path.join(AQUI, '..', 'DDL_FASE2_v0.34.sql')
M3 = os.path.join(AQUI, '..', '..', '..', 'backend', 'migrations', 'sql', '0027_planillas_destajo_pago.sql')
V35 = os.path.join(AQUI, '..', 'DDL_FASE2_v0.35.sql')

CABECERA = [
    '-- NEX.IA v2 · DDL · Fases 2 a 4 · v0.35',
    '-- v0.35 (migración 0027, D-130): Planillas P.3: destajo de Confección en la planilla, modalidades del mercado (planilla, a domicilio, honorarios, recibo simple) y pago al personal desde Tesorería.',
]

if __name__ == '__main__':
    v26 = open(V34).read().split('\n')
    cuerpo = v26[:1] + CABECERA + v26[1:]
    with open(V35, 'w') as f:
        f.write('\n'.join(cuerpo) + open(M3).read())
    print('DDL_FASE2_v0.35.sql')
