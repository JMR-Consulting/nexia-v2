"""Manufactura M.2 (primera parte): núcleo por OP con ruta de etapas, receta y avance (DDL v0.59, D-161).

Revision ID: 0051
Revises: 0050
"""
import os

from alembic import op

revision = '0051'
down_revision = '0050'
branch_labels = None
depends_on = None

SQL = os.path.join(os.path.dirname(__file__), '..', 'sql', '0051_manufactura_op.sql')


def upgrade():
    with open(SQL, encoding='utf-8') as f:
        ddl = f.read()
    cur = op.get_bind().connection.driver_connection.cursor()   # sin interpolación de parámetros
    cur.execute(ddl)
    cur.close()


def downgrade():
    raise RuntimeError('La migración 0051 no se revierte: se restaura desde respaldo')
