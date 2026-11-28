"""Seguridad operativa: límite de intentos en la base y permiso de producción del taller (DDL v0.24, D-118).

Revision ID: 0016
Revises: 0015
"""
import os

from alembic import op

revision = '0016'
down_revision = '0015'
branch_labels = None
depends_on = None

SQL = os.path.join(os.path.dirname(__file__), '..', 'sql', '0016_seguridad_operativa.sql')


def upgrade():
    with open(SQL, encoding='utf-8') as f:
        ddl = f.read()
    cur = op.get_bind().connection.driver_connection.cursor()   # sin interpolación de parámetros
    cur.execute(ddl)
    cur.close()


def downgrade():
    raise RuntimeError('La migración 0016 no se revierte: se restaura desde respaldo')
