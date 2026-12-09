"""Ventas: emisión electrónica de comprobantes en UBL 2.1 (DDL v0.85, D-194).

Revision ID: 0077
Revises: 0076
"""
import os

from alembic import op

revision = '0077'
down_revision = '0076'
branch_labels = None
depends_on = None

SQL = os.path.join(os.path.dirname(__file__), '..', 'sql', '0077_ventas_emision_electronica.sql')


def upgrade():
    with open(SQL, encoding='utf-8') as f:
        ddl = f.read()
    cur = op.get_bind().connection.driver_connection.cursor()   # sin interpolación de parámetros
    cur.execute(ddl)
    cur.close()


def downgrade():
    raise RuntimeError('La migración 0077 no se revierte: se restaura desde respaldo')
