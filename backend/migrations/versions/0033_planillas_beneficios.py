"""Planillas P.4: gratificaciones y depósito de CTS (DDL v0.41, D-136).

Revision ID: 0033
Revises: 0032
"""
import os

from alembic import op

revision = '0033'
down_revision = '0032'
branch_labels = None
depends_on = None

SQL = os.path.join(os.path.dirname(__file__), '..', 'sql', '0033_planillas_beneficios.sql')


def upgrade():
    with open(SQL, encoding='utf-8') as f:
        ddl = f.read()
    cur = op.get_bind().connection.driver_connection.cursor()   # sin interpolación de parámetros
    cur.execute(ddl)
    cur.close()


def downgrade():
    raise RuntimeError('La migración 0033 no se revierte: se restaura desde respaldo')
