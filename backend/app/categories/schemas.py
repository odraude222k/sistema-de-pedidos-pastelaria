from pydantic import BaseModel, ConfigDict, Field


class CategoriaCriarSchema(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    nome: str = Field(min_length=1, max_length=120)
    descricao: str | None = None
    ativo: bool = True


class CategoriaRespostaSchema(CategoriaCriarSchema):
    model_config = ConfigDict(from_attributes=True)

    id: int
