"""Planillas: construcción civil semanal por obra (DDL v0.38, D-133).

Revision ID: 0030
Revises: 0029
"""
import os

from alembic import op

revision = '0030'
down_revision = '0029'
branch_labels = None
depends_on = None

SQL = os.path.join(os.path.dirname(__file__), '..', 'sql', '0030_construccion_civil.sql')


def upgrade():
    with open(SQL, encoding='utf-8') as f:
        ddl = f.read()
    cur = op.get_bind().connection.driver_connection.cursor()   # sin interpolación de parámetros
    cur.execute(ddl)
    cur.close()


def downgrade():
    raise RuntimeError('La migración 0030 no se revierte: se restaura desde respaldo')
