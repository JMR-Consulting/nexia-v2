"""Manufactura M.5: acabado, distribución por talla, empaque por cajas y saldos de primera (DDL v0.63, D-165).

Revision ID: 0055
Revises: 0054
"""
import os

from alembic import op

revision = '0055'
down_revision = '0054'
branch_labels = None
depends_on = None

SQL = os.path.join(os.path.dirname(__file__), '..', 'sql', '0055_manufactura_acabado.sql')


def upgrade():
    with open(SQL, encoding='utf-8') as f:
        ddl = f.read()
    cur = op.get_bind().connection.driver_connection.cursor()   # sin interpolación de parámetros
    cur.execute(ddl)
    cur.close()


def downgrade():
    raise RuntimeError('La migración 0055 no se revierte: se restaura desde respaldo')
