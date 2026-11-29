"""NEXIA Confección: cierre de la orden con su costeo final (DDL v0.31, D-125).

Revision ID: 0023
Revises: 0022
"""
import os

from alembic import op

revision = '0023'
down_revision = '0022'
branch_labels = None
depends_on = None

SQL = os.path.join(os.path.dirname(__file__), '..', 'sql', '0023_confeccion_cierre_orden.sql')


def upgrade():
    with open(SQL, encoding='utf-8') as f:
        ddl = f.read()
    cur = op.get_bind().connection.driver_connection.cursor()   # sin interpolación de parámetros
    cur.execute(ddl)
    cur.close()


def downgrade():
    raise RuntimeError('La migración 0023 no se revierte: se restaura desde respaldo')
