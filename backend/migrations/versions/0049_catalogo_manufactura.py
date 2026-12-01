"""Catálogo: Manufactura con sus submódulos; Confección pasa a Costura (DDL v0.57, D-155).

Revision ID: 0049
Revises: 0048
"""
import os

from alembic import op

revision = '0049'
down_revision = '0048'
branch_labels = None
depends_on = None

SQL = os.path.join(os.path.dirname(__file__), '..', 'sql', '0049_catalogo_manufactura.sql')


def upgrade():
    with open(SQL, encoding='utf-8') as f:
        ddl = f.read()
    cur = op.get_bind().connection.driver_connection.cursor()   # sin interpolación de parámetros
    cur.execute(ddl)
    cur.close()


def downgrade():
    raise RuntimeError('La migración 0049 no se revierte: se restaura desde respaldo')
