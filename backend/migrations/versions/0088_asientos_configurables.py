"""Todos los asientos son configurables: productos en proceso por etapa y clase, no por cuenta (DDL v0.96, D-213).

Revision ID: 0088
Revises: 0087
"""
import os

from alembic import op

revision = '0088'
down_revision = '0087'
branch_labels = None
depends_on = None

SQL = os.path.join(os.path.dirname(__file__), '..', 'sql', '0088_asientos_configurables.sql')


def upgrade():
    with open(SQL, encoding='utf-8') as f:
        ddl = f.read()
    cur = op.get_bind().connection.driver_connection.cursor()   # sin interpolación de parámetros
    cur.execute(ddl)
    cur.close()


def downgrade():
    raise RuntimeError('La migración 0088 no se revierte: se restaura desde respaldo')
