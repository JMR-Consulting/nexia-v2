"""Catálogo: Comercial y exportación en un módulo; control tributario en Contabilidad (DDL v0.48, D-144).

Revision ID: 0040
Revises: 0039
"""
import os

from alembic import op

revision = '0040'
down_revision = '0039'
branch_labels = None
depends_on = None

SQL = os.path.join(os.path.dirname(__file__), '..', 'sql', '0040_catalogo_comercial_exportacion.sql')


def upgrade():
    with open(SQL, encoding='utf-8') as f:
        ddl = f.read()
    cur = op.get_bind().connection.driver_connection.cursor()   # sin interpolación de parámetros
    cur.execute(ddl)
    cur.close()


def downgrade():
    raise RuntimeError('La migración 0040 no se revierte: se restaura desde respaldo')
