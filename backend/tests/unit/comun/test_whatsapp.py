import pytest

from app.comun import whatsapp


def test_mensaje_de_plantilla_con_parametros_limpios():
    m = whatsapp.mensaje('51987654321', ['Ana', 'Estudio\tUno', 'línea 1\nlínea 2     fin', ''], 'nexia_vencimientos')
    assert m == {'messaging_product': 'whatsapp', 'recipient_type': 'individual', 'to': '51987654321', 'type': 'template',
                 'template': {'name': 'nexia_vencimientos', 'language': {'code': 'es'}, 'components': [{'type': 'body', 'parameters': [
                     {'type': 'text', 'text': 'Ana'}, {'type': 'text', 'text': 'Estudio Uno'}, {'type': 'text', 'text': 'línea 1 línea 2 fin'},
                     {'type': 'text', 'text': '-'}]}]}}
    assert len(whatsapp.parametro('x' * 400)) == 250


def test_sin_variables_no_esta_configurado_y_no_envia(monkeypatch):
    for v in ('NEXIA_WA_TOKEN', 'NEXIA_WA_TELEFONO_ID', 'NEXIA_WA_PLANTILLA'):
        monkeypatch.delenv(v, raising=False)
    assert whatsapp.configurado() is False
    with pytest.raises(RuntimeError, match='falta configurar WhatsApp de NEX.IA'):
        whatsapp.enviar('51987654321', ['a'])
