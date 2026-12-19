from pydantic import BaseModel, ConfigDict


class UsuarioSchema(BaseModel):
    model_config = ConfigDict(extra="forbid")

    nome: str
    email: str
    senha: str
