"""Comercial: cajas listas de Manufactura para el packing list (DDL v0.67, D-170).

Revision ID: 0059
Revises: 0058
"""
import os

from alembic import op

revision = '0059'
down_revision = '0058'
branch_labels = None
depends_on = None

SQL = os.path.join(os.path.dirname(__file__), '..', 'sql', '0059_comercial_cajas_listas.sql')


def upgrade():
    with open(SQL, encoding='utf-8') as f:
        ddl = f.read()
    cur = op.get_bind().connection.driver_connection.cursor()   # sin interpolación de parámetros
    cur.execute(ddl)
    cur.close()


def downgrade():
    raise RuntimeError('La migración 0059 no se revierte: se restaura desde respaldo')
