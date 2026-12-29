from pydantic import BaseModel, ConfigDict


class PedidoSchema(BaseModel):
    model_config = ConfigDict(extra="forbid")

    usuario: int
