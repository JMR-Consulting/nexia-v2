"""Edición NEXIA Confección con Ventas en alcance registro (DDL v0.29, D-123).

Revision ID: 0021
Revises: 0020
"""
import os

from alembic import op

revision = '0021'
down_revision = '0020'
branch_labels = None
depends_on = None

SQL = os.path.join(os.path.dirname(__file__), '..', 'sql', '0021_edicion_confeccion_ventas.sql')


def upgrade():
    with open(SQL, encoding='utf-8') as f:
        ddl = f.read()
    cur = op.get_bind().connection.driver_connection.cursor()   # sin interpolación de parámetros
    cur.execute(ddl)
    cur.close()


def downgrade():
    raise RuntimeError('La migración 0021 no se revierte: se restaura desde respaldo')
