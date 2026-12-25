import base64
import hashlib
import io
import zipfile

import pytest

from app.ventas.cpe import envio_gre
from app.ventas.cpe.envio import ErrorEnvio
from tests.unit.ventas.cpe.test_envio import _cdr


def test_cuerpo_del_envio_con_el_zip_en_base64_y_su_hash():
    c = envio_gre.cuerpo_envio('20608231359-09-T001-1', b'<DespatchAdvice/>')['archivo']
    z = base64.b64decode(c['arcGreZip'])
    assert (c['nomArchivo'], c['hashZip'], zipfile.ZipFile(io.BytesIO(z)).read('20608231359-09-T001-1.xml')) == (
        '20608231359-09-T001-1.zip', hashlib.sha256(z).hexdigest(), b'<DespatchAdvice/>')


def test_estado_en_proceso_aceptado_y_rechazado():
    assert envio_gre.leer_estado({'codRespuesta': '98'}) == {'estado': 'enviado', 'codigo': None, 'descripcion': 'SUNAT aún procesa la guía', 'observaciones': [], 'cdr': None}
    r = envio_gre.leer_estado({'codRespuesta': '0', 'arcCdr': base64.b64encode(_cdr(descripcion='La Guia numero T001-1, ha sido aceptada')).decode(), 'indCdrGenerado': '1'})
    assert (r['estado'], r['codigo'], r['descripcion']) == ('aceptado', '0', 'La Guia numero T001-1, ha sido aceptada')
    r = envio_gre.leer_estado({'codRespuesta': '99', 'indCdrGenerado': '0', 'error': {'numError': '2563', 'desError': 'El peso bruto total debe ser mayor a cero'}})
    assert r == {'estado': 'rechazado', 'codigo': '2563', 'descripcion': 'El peso bruto total debe ser mayor a cero', 'observaciones': [], 'cdr': None}
    r = envio_gre.leer_estado({'codRespuesta': '99', 'error': {'numError': "1; DROP TABLE x", 'desError': 'x'}})
    assert r['codigo'] is None


def test_respuestas_que_no_se_pueden_leer():
    for j, mensaje in (({'codRespuesta': '7'}, 'código de respuesta desconocido: 7'),
                       ({'codRespuesta': '0', 'indCdrGenerado': '0'}, 'SUNAT procesó la guía pero no devolvió su constancia de recepción'),
                       ({'codRespuesta': '0', 'arcCdr': '%%%'}, 'la constancia de recepción no está en base64')):
        with pytest.raises(ErrorEnvio, match=mensaje):
            envio_gre.leer_estado(j)
