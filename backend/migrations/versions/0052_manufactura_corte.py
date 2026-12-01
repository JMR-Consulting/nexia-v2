"""Manufactura M.3: orden de corte con tela por componente, atención del almacén, tendidos y mermas (DDL v0.60, D-162).

Revision ID: 0052
Revises: 0051
"""
import os

from alembic import op

revision = '0052'
down_revision = '0051'
branch_labels = None
depends_on = None

SQL = os.path.join(os.path.dirname(__file__), '..', 'sql', '0052_manufactura_corte.sql')


def upgrade():
    with open(SQL, encoding='utf-8') as f:
        ddl = f.read()
    cur = op.get_bind().connection.driver_connection.cursor()   # sin interpolación de parámetros
    cur.execute(ddl)
    cur.close()


def downgrade():
    raise RuntimeError('La migración 0052 no se revierte: se restaura desde respaldo')
