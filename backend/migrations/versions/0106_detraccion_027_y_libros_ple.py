"""Detracción 027 del transporte de carga y tipo de existencia del rubro (DDL v1.14, D-247).

Revision ID: 0106
Revises: 0105
"""
import os

from alembic import op

revision = '0106'
down_revision = '0105'
branch_labels = None
depends_on = None

SQL = os.path.join(os.path.dirname(__file__), '..', 'sql', '0106_detraccion_027_y_libros_ple.sql')


def upgrade():
    with open(SQL, encoding='utf-8') as f:
        ddl = f.read()
    cur = op.get_bind().connection.driver_connection.cursor()   # sin interpolación de parámetros
    cur.execute(ddl)
    cur.close()


def downgrade():
    raise RuntimeError('La migración 0106 no se revierte: se restaura desde respaldo')
