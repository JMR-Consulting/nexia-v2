"""Decisiones de Pablo sobre los pendientes: ediciones y tela de segunda (DDL v0.83, D-191).

Revision ID: 0075
Revises: 0074
"""
import os

from alembic import op

revision = '0075'
down_revision = '0074'
branch_labels = None
depends_on = None

SQL = os.path.join(os.path.dirname(__file__), '..', 'sql', '0075_decisiones_pendientes.sql')


def upgrade():
    with open(SQL, encoding='utf-8') as f:
        ddl = f.read()
    cur = op.get_bind().connection.driver_connection.cursor()   # sin interpolación de parámetros
    cur.execute(ddl)
    cur.close()


def downgrade():
    raise RuntimeError('La migración 0075 no se revierte: se restaura desde respaldo')
