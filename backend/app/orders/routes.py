from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.auth.dependencies import obter_usuario_autenticado
from app.auth.models import Usuario
from app.database import get_db
from app.orders.schemas import (
    ItemPedidoCriarSchema,
    ItemPedidoInclusaoRespostaSchema,
    ItemPedidoRemocaoRespostaSchema,
    ItensPedidoCriarSchema,
    ItensPedidoInclusaoRespostaSchema,
    PedidoStatusRespostaSchema,
)
from app.orders.services import (
    cancelar_pedido,
    confirmar_pedido,
    criar_ou_reutilizar_pedido,
    incluir_item_pedido,
    incluir_itens_pedido,
    remover_item_pedido,
)

router = APIRouter(prefix="/orders", tags=["Pedidos"])


@router.post("/pedido")
def criar_pedido(
    usuario: Annotated[Usuario, Depends(obter_usuario_autenticado)],
    session: Annotated[Session, Depends(get_db)],
):
    pedido, criado = criar_ou_reutilizar_pedido(usuario.id, session)
    mensagem = "Pedido criado com sucesso" if criado else "Pedido pendente reutilizado"
    return {
        "Mensagem": f"{mensagem}. ID do pedido {pedido.id}",
        "id": pedido.id,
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


@router.delete(
    "/{pedido_id}/items/{item_id}",
    response_model=ItemPedidoRemocaoRespostaSchema,
)
def remover_item(
    pedido_id: int,
    item_id: int,
    usuario: Annotated[Usuario, Depends(obter_usuario_autenticado)],
    session: Annotated[Session, Depends(get_db)],
):
    preco_pedido = remover_item_pedido(pedido_id, item_id, usuario.id, session)
    return {"pedido_id": pedido_id, "item_id": item_id, "preco_pedido": preco_pedido}


@router.post("/{pedido_id}/confirmar", response_model=PedidoStatusRespostaSchema)
def confirmar(
    pedido_id: int,
    usuario: Annotated[Usuario, Depends(obter_usuario_autenticado)],
    session: Annotated[Session, Depends(get_db)],
):
    pedido = confirmar_pedido(pedido_id, usuario.id, session)
    return {
        "pedido_id": pedido.id,
        "status": pedido.status,
        "preco_pedido": pedido.preco,
    }


@router.post("/{pedido_id}/cancelar", response_model=PedidoStatusRespostaSchema)
def cancelar(
    pedido_id: int,
    usuario: Annotated[Usuario, Depends(obter_usuario_autenticado)],
    session: Annotated[Session, Depends(get_db)],
):
    pedido = cancelar_pedido(pedido_id, usuario.id, session)
    return {
        "pedido_id": pedido.id,
        "status": pedido.status,
        "preco_pedido": pedido.preco,
    }
