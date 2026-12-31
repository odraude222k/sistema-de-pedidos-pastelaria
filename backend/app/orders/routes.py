from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.auth.dependencies import obter_usuario_autenticado
from app.auth.models import Usuario
from app.database import get_db
from app.orders.models import Pedido
from app.orders.schemas import PedidoSchema

router = APIRouter(prefix="/orders", tags=["Pedidos"])


@router.post("/pedido")
async def criar_pedido(
    usuario: Annotated[
        Usuario, Depends(obter_usuario_autenticado)
    ],
    session: Annotated[Session, Depends(get_db)],
):
    novo_pedido = Pedido(usuario=usuario.id)

    session.add(novo_pedido)
    session.commit()

    return {"Mensagem": f"Pedido criado com sucesso. ID do pedido {novo_pedido.id}"}
