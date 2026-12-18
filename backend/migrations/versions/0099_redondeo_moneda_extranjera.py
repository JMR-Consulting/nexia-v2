"""Ajuste de redondeo de la conversión a moneda funcional en el asiento (DDL v1.07, D-227).

Revision ID: 0099
Revises: 0098
"""
import os

from alembic import op

revision = '0099'
down_revision = '0098'
branch_labels = None
depends_on = None

SQL = os.path.join(os.path.dirname(__file__), '..', 'sql', '0099_redondeo_moneda_extranjera.sql')


def upgrade():
    with open(SQL, encoding='utf-8') as f:
        ddl = f.read()
    cur = op.get_bind().connection.driver_connection.cursor()   # sin interpolación de parámetros
    cur.execute(ddl)
    cur.close()


def downgrade():
    raise RuntimeError('La migración 0099 no se revierte: se restaura desde respaldo')
