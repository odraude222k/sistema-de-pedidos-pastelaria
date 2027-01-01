from datetime import datetime
from decimal import Decimal
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, model_validator

NomeProduto = Annotated[str, Field(min_length=1, max_length=120)]
PrecoProduto = Annotated[Decimal, Field(ge=0, max_digits=10, decimal_places=2)]
IdCategoria = Annotated[int, Field(gt=0, strict=True)]


class ProdutoCriarSchema(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    categoria_id: IdCategoria
    nome: NomeProduto
    descricao: str | None = None
    preco: PrecoProduto
    imagem_url: str | None = None
    ativo: bool = True


class ProdutoAtualizarSchema(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    categoria_id: IdCategoria | None = None
    nome: NomeProduto | None = None
    descricao: str | None = None
    preco: PrecoProduto | None = None
    imagem_url: str | None = None
    ativo: bool | None = None

    @model_validator(mode="after")
    def validar_campos_obrigatorios(self):
        for campo in {"categoria_id", "nome", "preco", "ativo"} & self.model_fields_set:
            if getattr(self, campo) is None:
                raise ValueError(f"O campo {campo} não pode ser nulo")
        return self


class ProdutoRespostaSchema(ProdutoCriarSchema):
    model_config = ConfigDict(from_attributes=True)

    id: int
    criado_em: datetime
    atualizado_em: datetime
