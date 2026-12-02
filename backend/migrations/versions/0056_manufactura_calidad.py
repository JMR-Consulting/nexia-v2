"""Manufactura M.6: calidad por etapa con tabla de defectos e inspecciones (DDL v0.64, D-166).

Revision ID: 0056
Revises: 0055
"""
import os

from alembic import op

revision = '0056'
down_revision = '0055'
branch_labels = None
depends_on = None

SQL = os.path.join(os.path.dirname(__file__), '..', 'sql', '0056_manufactura_calidad.sql')


def upgrade():
    with open(SQL, encoding='utf-8') as f:
        ddl = f.read()
    cur = op.get_bind().connection.driver_connection.cursor()   # sin interpolación de parámetros
    cur.execute(ddl)
    cur.close()


def downgrade():
    raise RuntimeError('La migración 0056 no se revierte: se restaura desde respaldo')
