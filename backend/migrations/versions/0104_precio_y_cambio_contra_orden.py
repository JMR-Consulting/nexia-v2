"""Factura contra la orden: ajuste de precio en el kárdex y diferencia de cambio (DDL v1.12, D-237).

Revision ID: 0104
Revises: 0103
"""
import os

from alembic import op

revision = '0104'
down_revision = '0103'
branch_labels = None
depends_on = None

SQL = os.path.join(os.path.dirname(__file__), '..', 'sql', '0104_precio_y_cambio_contra_orden.sql')


def upgrade():
    with open(SQL, encoding='utf-8') as f:
        ddl = f.read()
    cur = op.get_bind().connection.driver_connection.cursor()   # sin interpolación de parámetros
    cur.execute(ddl)
    cur.close()


def downgrade():
    raise RuntimeError('La migración 0104 no se revierte: se restaura desde respaldo')
