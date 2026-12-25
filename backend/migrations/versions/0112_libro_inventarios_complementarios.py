"""Libro de Inventarios y Balances complementario (DDL v1.20, D-253).

Revision ID: 0112
Revises: 0111
"""
import os

from alembic import op

revision = '0112'
down_revision = '0111'
branch_labels = None
depends_on = None

SQL = os.path.join(os.path.dirname(__file__), '..', 'sql', '0112_libro_inventarios_complementarios.sql')


def upgrade():
    with open(SQL, encoding='utf-8') as f:
        ddl = f.read()
    cur = op.get_bind().connection.driver_connection.cursor()   # sin interpolación de parámetros
    cur.execute(ddl)
    cur.close()


def downgrade():
    raise RuntimeError('La migración 0112 no se revierte: se restaura desde respaldo')
