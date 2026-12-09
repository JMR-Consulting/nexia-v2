"""Agroexportación: costo de la fruta propia separado (DDL v0.88, D-200).

Revision ID: 0080
Revises: 0079
"""
import os

from alembic import op

revision = '0080'
down_revision = '0079'
branch_labels = None
depends_on = None

SQL = os.path.join(os.path.dirname(__file__), '..', 'sql', '0080_agro_fruta_propia.sql')


def upgrade():
    with open(SQL, encoding='utf-8') as f:
        ddl = f.read()
    cur = op.get_bind().connection.driver_connection.cursor()   # sin interpolación de parámetros
    cur.execute(ddl)
    cur.close()


def downgrade():
    raise RuntimeError('La migración 0080 no se revierte: se restaura desde respaldo')
