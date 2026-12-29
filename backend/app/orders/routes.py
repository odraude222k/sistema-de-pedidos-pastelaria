from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.orders.models import Pedido
from app.orders.schemas import PedidoSchema

router = APIRouter(prefix="/orders", tags=["Pedidos"])


@router.post("/pedido")
async def criar_pedido(
    pedido_schema: PedidoSchema,
    session: Annotated[Session, Depends(get_db)],
):
    novo_pedido = Pedido(usuario=pedido_schema.usuario)
    session.add(novo_pedido)
    session.commit()

    return {"Mensagem": f"Pedido criado com sucesso. ID do pedido {novo_pedido.id}"}
