from pydantic import BaseModel, ConfigDict


class UsuarioSchema(BaseModel):
    model_config = ConfigDict(extra="forbid")

    nome: str
    email: str
    senha: str


class LoginSchema(BaseModel):
    model_config = ConfigDict(extra="forbid")
    email: str
    senha: str


class RefreshTokenSchema(BaseModel):
    refresh_token: str
