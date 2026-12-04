"""Textil: tela teñida de segunda y visto bueno de calidad (DDL v0.77, D-183).

Revision ID: 0069
Revises: 0068
"""
import os

from alembic import op

revision = '0069'
down_revision = '0068'
branch_labels = None
depends_on = None

SQL = os.path.join(os.path.dirname(__file__), '..', 'sql', '0069_textil_segunda_visto_bueno.sql')


def upgrade():
    with open(SQL, encoding='utf-8') as f:
        ddl = f.read()
    cur = op.get_bind().connection.driver_connection.cursor()   # sin interpolación de parámetros
    cur.execute(ddl)
    cur.close()


def downgrade():
    raise RuntimeError('La migración 0069 no se revierte: se restaura desde respaldo')
