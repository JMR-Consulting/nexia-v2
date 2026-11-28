"""Respaldo fuera del servidor: archivo con huella, retención por días y simulacro de restauración (D-118)."""
import os
import sys
from datetime import datetime, timezone

import boto3
from moto import mock_aws

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))), 'scripts'))
import respaldo_nube  # noqa: E402

from tests.integration.utils.datos import empresa  # noqa: E402

AHORA = datetime(2026, 11, 28, 8, 0, 0, tzinfo=timezone.utc)


def test_respalda_con_huella_borra_lo_antiguo_y_el_simulacro_restaura(cliente, url_admin_bd, tmp_path):
    empresa(url_admin_bd)
    d = respaldo_nube.Destino(f'archivo://{tmp_path}')
    (tmp_path / 'nexia_20261001T080000Z.dump').write_bytes(b'viejo')
    (tmp_path / 'nexia_20261001T080000Z.dump.sha256').write_text('x  nexia_20261001T080000Z.dump\n')
    (tmp_path / 'otro_archivo.txt').write_text('no es respaldo')
    r = respaldo_nube.respaldar(d, url_admin_bd, 30, AHORA)
    assert (r['accion'], r['archivo'], r['borrados_por_antiguedad'], len(r['sha256'])) == ('respaldo', 'nexia_20261128T080000Z.dump', 1, 64)
    assert sorted(os.listdir(tmp_path)) == ['nexia_20261128T080000Z.dump', 'nexia_20261128T080000Z.dump.sha256', 'otro_archivo.txt']
    s = respaldo_nube.simulacro(d, url_admin_bd, AHORA)
    assert (s['correcto'], s['tablas_faltantes'], s['tablas_con_mas_filas_que_el_origen'], s['horas_antiguedad'], s['tablas'] > 80) == (True, [], {}, 0.0, True)


def test_el_simulacro_rechaza_un_respaldo_danado(cliente, url_admin_bd, tmp_path):
    d = respaldo_nube.Destino(f'archivo://{tmp_path}')
    respaldo_nube.respaldar(d, url_admin_bd, 30, AHORA)
    with open(tmp_path / 'nexia_20261128T080000Z.dump', 'ab') as f:
        f.write(b'alterado')
    try:
        respaldo_nube.simulacro(d, url_admin_bd, AHORA)
        assert False, 'debió rechazar el respaldo'
    except RuntimeError as ex:
        assert str(ex) == 'la huella de nexia_20261128T080000Z.dump no coincide: el respaldo está dañado'


def test_destino_compatible_con_s3(cliente, url_admin_bd, monkeypatch):
    monkeypatch.setenv('AWS_ACCESS_KEY_ID', 'prueba'); monkeypatch.setenv('AWS_SECRET_ACCESS_KEY', 'prueba'); monkeypatch.setenv('AWS_DEFAULT_REGION', 'us-east-1')
    monkeypatch.delenv('AWS_ENDPOINT_URL', raising=False)
    with mock_aws():
        boto3.client('s3').create_bucket(Bucket='respaldos')
        d = respaldo_nube.Destino('s3://respaldos/nexia-prod')
        r = respaldo_nube.respaldar(d, url_admin_bd, 30, AHORA)
        claves = sorted(o['Key'] for o in boto3.client('s3').list_objects_v2(Bucket='respaldos')['Contents'])
        assert claves == ['nexia-prod/nexia_20261128T080000Z.dump', 'nexia-prod/nexia_20261128T080000Z.dump.sha256']
        assert respaldo_nube.simulacro(d, url_admin_bd, AHORA)['correcto'] is True
        assert r['bytes'] > 0
