import pytest
from pydantic import ValidationError

from app.seguridad.roles_router import UsuarioExistente

ROL = '5f1c9b2e-6a77-4f0e-9d2b-1f8f3d6c2a10'


def test_usuario_existente_con_correo_en_minusculas_y_rol():
    assert UsuarioExistente(correo=' Contador@Estudio.PE ', rol_id=ROL).correo == 'contador@estudio.pe'


def test_usuario_existente_rechaza_correo_invalido_rol_invalido_y_campos_extra():
    for d in ({'correo': 'sin-arroba', 'rol_id': ROL}, {'correo': 'a@b.pe', 'rol_id': 'x'}, {'correo': 'a@b.pe', 'rol_id': ROL, 'clave': 'Clave-nueva-2026'},
              {'correo': 'a@b.pe'}):
        with pytest.raises(ValidationError):
            UsuarioExistente(**d)
