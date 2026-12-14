"""Construcción civil: feriado laborado (DDL v1.04, D-222).

Revision ID: 0096
Revises: 0095
"""
import os

from alembic import op

revision = '0096'
down_revision = '0095'
branch_labels = None
depends_on = None

SQL = os.path.join(os.path.dirname(__file__), '..', 'sql', '0096_construccion_feriado_laborado.sql')


def upgrade():
    with open(SQL, encoding='utf-8') as f:
        ddl = f.read()
    cur = op.get_bind().connection.driver_connection.cursor()   # sin interpolación de parámetros
    cur.execute(ddl)
    cur.close()


def downgrade():
    raise RuntimeError('La migración 0096 no se revierte: se restaura desde respaldo')
