"""Pago de tributos en Tesorería (DDL v1.10, D-232).

Revision ID: 0102
Revises: 0101
"""
import os

from alembic import op

revision = '0102'
down_revision = '0101'
branch_labels = None
depends_on = None

SQL = os.path.join(os.path.dirname(__file__), '..', 'sql', '0102_pago_tributos.sql')


def upgrade():
    with open(SQL, encoding='utf-8') as f:
        ddl = f.read()
    cur = op.get_bind().connection.driver_connection.cursor()   # sin interpolación de parámetros
    cur.execute(ddl)
    cur.close()


def downgrade():
    raise RuntimeError('La migración 0102 no se revierte: se restaura desde respaldo')
