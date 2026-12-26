"""Libro de Inventarios y Balances: capital y títulos (DDL v1.21, D-254).

Revision ID: 0113
Revises: 0112
"""
import os

from alembic import op

revision = '0113'
down_revision = '0112'
branch_labels = None
depends_on = None

SQL = os.path.join(os.path.dirname(__file__), '..', 'sql', '0113_libro_inventarios_capital_titulos.sql')


def upgrade():
    with open(SQL, encoding='utf-8') as f:
        ddl = f.read()
    cur = op.get_bind().connection.driver_connection.cursor()   # sin interpolación de parámetros
    cur.execute(ddl)
    cur.close()


def downgrade():
    raise RuntimeError('La migración 0113 no se revierte: se restaura desde respaldo')
