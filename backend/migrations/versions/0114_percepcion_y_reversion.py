"""Comprobante de percepción y reversión (DDL v1.22, D-255).

Revision ID: 0114
Revises: 0113
"""
import os

from alembic import op

revision = '0114'
down_revision = '0113'
branch_labels = None
depends_on = None

SQL = os.path.join(os.path.dirname(__file__), '..', 'sql', '0114_percepcion_y_reversion.sql')


def upgrade():
    with open(SQL, encoding='utf-8') as f:
        ddl = f.read()
    cur = op.get_bind().connection.driver_connection.cursor()   # sin interpolación de parámetros
    cur.execute(ddl)
    cur.close()


def downgrade():
    raise RuntimeError('La migración 0114 no se revierte: se restaura desde respaldo')
