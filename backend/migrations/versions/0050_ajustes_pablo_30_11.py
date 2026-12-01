"""Ajustes del 30/11: tolerancia de embarque por cliente, guía según el rubro y reclamo de la mayor merma (DDL v0.58, D-156 a D-158).

Revision ID: 0050
Revises: 0049
"""
import os

from alembic import op

revision = '0050'
down_revision = '0049'
branch_labels = None
depends_on = None

SQL = os.path.join(os.path.dirname(__file__), '..', 'sql', '0050_ajustes_pablo_30_11.sql')


def upgrade():
    with open(SQL, encoding='utf-8') as f:
        ddl = f.read()
    cur = op.get_bind().connection.driver_connection.cursor()   # sin interpolación de parámetros
    cur.execute(ddl)
    cur.close()


def downgrade():
    raise RuntimeError('La migración 0050 no se revierte: se restaura desde respaldo')
