"""Activo fijo AF.1: clases, bienes, lecturas de uso y depreciación mensual (DDL v0.90, D-205).

Revision ID: 0082
Revises: 0081
"""
import os

from alembic import op

revision = '0082'
down_revision = '0081'
branch_labels = None
depends_on = None

SQL = os.path.join(os.path.dirname(__file__), '..', 'sql', '0082_activo_fijo.sql')


def upgrade():
    with open(SQL, encoding='utf-8') as f:
        ddl = f.read()
    cur = op.get_bind().connection.driver_connection.cursor()   # sin interpolación de parámetros
    cur.execute(ddl)
    cur.close()


def downgrade():
    raise RuntimeError('La migración 0082 no se revierte: se restaura desde respaldo')
