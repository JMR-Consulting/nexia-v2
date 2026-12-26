"""Avisos del Estudio contable (DDL v1.23, D-256).

Revision ID: 0115
Revises: 0114
"""
import os

from alembic import op

revision = '0115'
down_revision = '0114'
branch_labels = None
depends_on = None

SQL = os.path.join(os.path.dirname(__file__), '..', 'sql', '0115_avisos_estudio.sql')


def upgrade():
    with open(SQL, encoding='utf-8') as f:
        ddl = f.read()
    cur = op.get_bind().connection.driver_connection.cursor()   # sin interpolación de parámetros
    cur.execute(ddl)
    cur.close()


def downgrade():
    raise RuntimeError('La migración 0115 no se revierte: se restaura desde respaldo')
