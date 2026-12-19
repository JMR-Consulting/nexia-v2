from pydantic import BaseModel, ConfigDict, Field


class Estricto(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)


class Login(Estricto):
    correo: str = Field(min_length=3, max_length=254, pattern=r'^[^@\s]+@[^@\s]+$')
    clave: str = Field(min_length=8, max_length=128)


class CambioEmpresa(Estricto):
    ruc: str = Field(pattern=r'^(10|15|17|20)[0-9]{9}$')


class CambioClave(Estricto):
    actual: str = Field(min_length=8, max_length=128)
    nueva: str = Field(min_length=10, max_length=72)
