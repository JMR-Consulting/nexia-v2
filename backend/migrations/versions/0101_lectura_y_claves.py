"""Permiso para consultar planillas, seguridad y auditoría; cambio y restablecimiento de clave (DDL v1.09, D-229).

Revision ID: 0101
Revises: 0100
"""
import os

from alembic import op

revision = '0101'
down_revision = '0100'
branch_labels = None
depends_on = None

SQL = os.path.join(os.path.dirname(__file__), '..', 'sql', '0101_lectura_y_claves.sql')


def upgrade():
    with open(SQL, encoding='utf-8') as f:
        ddl = f.read()
    cur = op.get_bind().connection.driver_connection.cursor()   # sin interpolación de parámetros
    cur.execute(ddl)
    cur.close()


def downgrade():
    raise RuntimeError('La migración 0101 no se revierte: se restaura desde respaldo')
