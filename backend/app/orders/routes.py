from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.auth.dependencies import obter_usuario_autenticado
from app.auth.models import Usuario
from app.database import get_db
from app.orders.models import Pedido
from app.orders.schemas import (
    ItemPedidoCriarSchema,
    ItemPedidoInclusaoRespostaSchema,
    ItensPedidoCriarSchema,
    ItensPedidoInclusaoRespostaSchema,
)
from app.orders.services import incluir_item_pedido, incluir_itens_pedido

router = APIRouter(prefix="/orders", tags=["Pedidos"])


@router.post("/pedido")
async def criar_pedido(
    usuario: Annotated[Usuario, Depends(obter_usuario_autenticado)],
    session: Annotated[Session, Depends(get_db)],
):
    novo_pedido = Pedido(usuario=usuario.id)

    session.add(novo_pedido)
    session.commit()

    return {
        "Mensagem": f"Pedido criado com sucesso. ID do pedido {novo_pedido.id}",
        "id": novo_pedido.id,
    }


@router.post(
    "/{pedido_id}/items",
    response_model=ItemPedidoInclusaoRespostaSchema,
    status_code=201,
)
def adicionar_item(
    pedido_id: int,
    dados: ItemPedidoCriarSchema,
    usuario: Annotated[Usuario, Depends(obter_usuario_autenticado)],
    session: Annotated[Session, Depends(get_db)],
):
    item, preco_pedido = incluir_item_pedido(pedido_id, usuario.id, dados, session)
    return {"item": item, "preco_pedido": preco_pedido}


@router.post(
    "/{pedido_id}/items/batch",
    response_model=ItensPedidoInclusaoRespostaSchema,
    status_code=201,
)
def adicionar_itens(
    pedido_id: int,
    dados: ItensPedidoCriarSchema,
    usuario: Annotated[Usuario, Depends(obter_usuario_autenticado)],
    session: Annotated[Session, Depends(get_db)],
):
    itens, preco_pedido = incluir_itens_pedido(
        pedido_id, usuario.id, dados.itens, session
    )
    return {"itens": itens, "preco_pedido": preco_pedido}
