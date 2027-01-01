from decimal import Decimal

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.orders.models import ItemPedido, Pedido
from app.orders.schemas import ItemPedidoCriarSchema
from app.products.models import Produto

LIMITE_PRECO_PEDIDO = Decimal("9999999999999999.99")


def obter_pedido_editavel(pedido_id: int, usuario_id: int, session: Session) -> Pedido:
    # Bloqueia o pedido até o commit para evitar perda de atualização do total.
    pedido = session.scalar(
        select(Pedido)
        .where(Pedido.id == pedido_id, Pedido.usuario == usuario_id)
        .with_for_update()
    )
    if pedido is None:
        raise HTTPException(status_code=404, detail="Pedido não encontrado")
    if pedido.status != "PENDENTE":
        raise HTTPException(status_code=409, detail="O pedido não pode ser alterado")
    return pedido


def incluir_item_pedido(
    pedido_id: int, usuario_id: int, dados: ItemPedidoCriarSchema, session: Session
) -> tuple[ItemPedido, Decimal]:
    itens, preco_pedido = incluir_itens_pedido(pedido_id, usuario_id, [dados], session)
    return itens[0], preco_pedido


def incluir_itens_pedido(
    pedido_id: int,
    usuario_id: int,
    dados: list[ItemPedidoCriarSchema],
    session: Session,
) -> tuple[list[ItemPedido], Decimal]:
    pedido = obter_pedido_editavel(pedido_id, usuario_id, session)

    # Bloqueia os produtos em ordem consistente, inclusive entre pedidos distintos.
    ids_produtos = {item.produto_id for item in dados}
    produtos = {
        produto.id: produto
        for produto in session.scalars(
            select(Produto)
            .where(Produto.id.in_(ids_produtos))
            .order_by(Produto.id)
            .with_for_update()
        )
    }
    itens = []
    novo_total = pedido.preco
    for dados_item in dados:
        produto = produtos.get(dados_item.produto_id)
        if produto is None:
            raise HTTPException(status_code=404, detail="Produto não encontrado")
        if not produto.ativo or not produto.categoria.ativo:
            raise HTTPException(status_code=409, detail="Produto indisponível")

        item = ItemPedido(
            pedido_id=pedido.id,
            produto_id=produto.id,
            quantidade=dados_item.quantidade,
            preco_unitario=produto.preco,
            observacao=dados_item.observacao,
        )
        itens.append(item)
        novo_total += item.preco_total

    if novo_total > LIMITE_PRECO_PEDIDO:
        raise HTTPException(status_code=409, detail="Valor máximo do pedido excedido")

    session.add_all(itens)
    pedido.preco = novo_total
    session.commit()
    return itens, pedido.preco


def remover_item_pedido(
    pedido_id: int, item_id: int, usuario_id: int, session: Session
) -> Decimal:
    pedido = obter_pedido_editavel(pedido_id, usuario_id, session)
    item = session.scalar(
        select(ItemPedido).where(
            ItemPedido.id == item_id, ItemPedido.pedido_id == pedido.id
        )
    )
    if item is None:
        raise HTTPException(status_code=404, detail="Item não encontrado no pedido")

    novo_total = pedido.preco - item.preco_total
    if novo_total < 0:
        raise HTTPException(status_code=409, detail="Valor do pedido inconsistente")

    session.delete(item)
    pedido.preco = novo_total
    session.commit()
    return pedido.preco
