"""Confección: taller externo con RUC ligado a la orden (DDL v0.40, D-135).

Revision ID: 0032
Revises: 0031
"""
import os

from alembic import op

revision = '0032'
down_revision = '0031'
branch_labels = None
depends_on = None

SQL = os.path.join(os.path.dirname(__file__), '..', 'sql', '0032_confeccion_subcontratos.sql')


def upgrade():
    with open(SQL, encoding='utf-8') as f:
        ddl = f.read()
    cur = op.get_bind().connection.driver_connection.cursor()   # sin interpolación de parámetros
    cur.execute(ddl)
    cur.close()


def downgrade():
    raise RuntimeError('La migración 0032 no se revierte: se restaura desde respaldo')
