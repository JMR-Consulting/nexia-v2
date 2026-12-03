"""Manufactura P-90: costo minuto, segundas a costo cero e ingreso por partes (DDL v0.69, D-172).

Revision ID: 0061
Revises: 0060
"""
import os

from alembic import op

revision = '0061'
down_revision = '0060'
branch_labels = None
depends_on = None

SQL = os.path.join(os.path.dirname(__file__), '..', 'sql', '0061_manufactura_p90.sql')


def upgrade():
    with open(SQL, encoding='utf-8') as f:
        ddl = f.read()
    cur = op.get_bind().connection.driver_connection.cursor()   # sin interpolación de parámetros
    cur.execute(ddl)
    cur.close()


def downgrade():
    raise RuntimeError('La migración 0061 no se revierte: se restaura desde respaldo')
