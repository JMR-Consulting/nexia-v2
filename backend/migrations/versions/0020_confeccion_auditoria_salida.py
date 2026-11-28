"""NEXIA Confección: auditoría del cliente, salida de prendas y factura (DDL v0.28, D-122).

Revision ID: 0020
Revises: 0019
"""
import os

from alembic import op

revision = '0020'
down_revision = '0019'
branch_labels = None
depends_on = None

SQL = os.path.join(os.path.dirname(__file__), '..', 'sql', '0020_confeccion_auditoria_salida.sql')


def upgrade():
    with open(SQL, encoding='utf-8') as f:
        ddl = f.read()
    cur = op.get_bind().connection.driver_connection.cursor()   # sin interpolación de parámetros
    cur.execute(ddl)
    cur.close()


def downgrade():
    raise RuntimeError('La migración 0020 no se revierte: se restaura desde respaldo')
