"""Orden de compra, recepción y factura contra la orden (DDL v1.11, D-235).

Revision ID: 0103
Revises: 0102
"""
import os

from alembic import op

revision = '0103'
down_revision = '0102'
branch_labels = None
depends_on = None

SQL = os.path.join(os.path.dirname(__file__), '..', 'sql', '0103_orden_compra_recepcion.sql')


def upgrade():
    with open(SQL, encoding='utf-8') as f:
        ddl = f.read()
    cur = op.get_bind().connection.driver_connection.cursor()   # sin interpolación de parámetros
    cur.execute(ddl)
    cur.close()


def downgrade():
    raise RuntimeError('La migración 0103 no se revierte: se restaura desde respaldo')
