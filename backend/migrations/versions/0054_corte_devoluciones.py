"""Manufactura M.3: devolución de primera a la 24 y desperdicio vendible a la 22 (DDL v0.62, D-164).

Revision ID: 0054
Revises: 0053
"""
import os

from alembic import op

revision = '0054'
down_revision = '0053'
branch_labels = None
depends_on = None

SQL = os.path.join(os.path.dirname(__file__), '..', 'sql', '0054_corte_devoluciones.sql')


def upgrade():
    with open(SQL, encoding='utf-8') as f:
        ddl = f.read()
    cur = op.get_bind().connection.driver_connection.cursor()   # sin interpolación de parámetros
    cur.execute(ddl)
    cur.close()


def downgrade():
    raise RuntimeError('La migración 0054 no se revierte: se restaura desde respaldo')
