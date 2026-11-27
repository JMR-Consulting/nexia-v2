"""Alcance registro/completo de Compras y Ventas y permisos de registro (DDL v0.15, D-103).

Revision ID: 0007
Revises: 0006
"""
import os

from alembic import op

revision = '0007'
down_revision = '0006'
branch_labels = None
depends_on = None

SQL = os.path.join(os.path.dirname(__file__), '..', 'sql', '0007_compras_registro.sql')


def upgrade():
    with open(SQL, encoding='utf-8') as f:
        ddl = f.read()
    cur = op.get_bind().connection.driver_connection.cursor()   # sin interpolación de parámetros
    cur.execute(ddl)
    cur.close()


def downgrade():
    raise RuntimeError('La migración 0007 no se revierte: se restaura desde respaldo')
