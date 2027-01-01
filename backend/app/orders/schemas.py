from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field


class PedidoSchema(BaseModel):
    model_config = ConfigDict(extra="forbid")

    usuario: int


class ItemPedidoCriarSchema(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    produto_id: int = Field(gt=0, strict=True)
    quantidade: int = Field(default=1, ge=1, le=1000, strict=True)
    observacao: str | None = Field(default=None, max_length=500)


class ItensPedidoCriarSchema(BaseModel):
    model_config = ConfigDict(extra="forbid")

    itens: list[ItemPedidoCriarSchema] = Field(min_length=1, max_length=100)


class ItemPedidoRespostaSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    pedido_id: int
    produto_id: int
    quantidade: int
    preco_unitario: Decimal
    preco_total: Decimal
    observacao: str | None


class ItemPedidoInclusaoRespostaSchema(BaseModel):
    item: ItemPedidoRespostaSchema
    preco_pedido: Decimal


class ItensPedidoInclusaoRespostaSchema(BaseModel):
    itens: list[ItemPedidoRespostaSchema]
    preco_pedido: Decimal


class ItemPedidoRemocaoRespostaSchema(BaseModel):
    pedido_id: int
    item_id: int
    preco_pedido: Decimal


class PedidoStatusRespostaSchema(BaseModel):
    pedido_id: int
    status: str
    preco_pedido: Decimal
