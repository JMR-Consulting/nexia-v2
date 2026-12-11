"""Transporte T.1: unidades, viajes y costo por kilómetro (DDL v0.92, D-207).

Revision ID: 0084
Revises: 0083
"""
import os

from alembic import op

revision = '0084'
down_revision = '0083'
branch_labels = None
depends_on = None

SQL = os.path.join(os.path.dirname(__file__), '..', 'sql', '0084_transporte.sql')


def upgrade():
    with open(SQL, encoding='utf-8') as f:
        ddl = f.read()
    cur = op.get_bind().connection.driver_connection.cursor()   # sin interpolación de parámetros
    cur.execute(ddl)
    cur.close()


def downgrade():
    raise RuntimeError('La migración 0084 no se revierte: se restaura desde respaldo')
