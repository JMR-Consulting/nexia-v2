"""Planillas P.4b: liquidación de beneficios sociales (DDL v0.42, D-137).

Revision ID: 0034
Revises: 0033
"""
import os

from alembic import op

revision = '0034'
down_revision = '0033'
branch_labels = None
depends_on = None

SQL = os.path.join(os.path.dirname(__file__), '..', 'sql', '0034_planillas_liquidacion.sql')


def upgrade():
    with open(SQL, encoding='utf-8') as f:
        ddl = f.read()
    cur = op.get_bind().connection.driver_connection.cursor()   # sin interpolación de parámetros
    cur.execute(ddl)
    cur.close()


def downgrade():
    raise RuntimeError('La migración 0034 no se revierte: se restaura desde respaldo')
