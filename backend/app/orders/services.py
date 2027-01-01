from datetime import UTC, datetime, timedelta
from decimal import Decimal

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth.models import Usuario
from app.orders.models import ItemPedido, Pedido
from app.orders.schemas import ItemPedidoCriarSchema
from app.products.models import Produto

LIMITE_PRECO_PEDIDO = Decimal("9999999999999999.99")
PRAZO_PEDIDO_PENDENTE = timedelta(hours=24)


def pedido_expirado(pedido: Pedido, agora: datetime) -> bool:
    atualizado = pedido.atualizado_em
    if atualizado.tzinfo is None:
        atualizado = atualizado.replace(tzinfo=UTC)
    return agora - atualizado >= PRAZO_PEDIDO_PENDENTE


def recalcular_total_pedido(pedido: Pedido, session: Session) -> int:
    # A sessão de produção tem autoflush desabilitado. Inclui todas as mudanças
    # da transação antes de consultar os itens efetivamente persistidos.
    session.flush()
    itens = session.execute(
        select(ItemPedido.quantidade, ItemPedido.preco_unitario).where(
            ItemPedido.pedido_id == pedido.id
        )
    ).all()
    total = sum((quantidade * preco for quantidade, preco in itens), Decimal("0.00"))
    if total > LIMITE_PRECO_PEDIDO:
        session.rollback()
        raise HTTPException(status_code=409, detail="Valor máximo do pedido excedido")
    pedido.preco = total
    return len(itens)


def criar_ou_reutilizar_pedido(
    usuario_id: int, session: Session
) -> tuple[Pedido, bool]:
    # Serializa criações concorrentes de um mesmo usuário no PostgreSQL.
    session.scalar(select(Usuario.id).where(Usuario.id == usuario_id).with_for_update())
    agora = datetime.now(UTC)
    pedido = session.scalar(
        select(Pedido)
        .where(Pedido.usuario == usuario_id, Pedido.status == "PENDENTE")
        .with_for_update()
    )
    if pedido is not None:
        recalcular_total_pedido(pedido, session)
        if not pedido_expirado(pedido, agora):
            pedido.atualizado_em = agora
            session.commit()
            return pedido, False
        pedido.status = "CANCELADO"
        pedido.atualizado_em = agora
        session.flush()

    pedido = Pedido(usuario=usuario_id)
    pedido.atualizado_em = agora
    session.add(pedido)
    session.commit()
    return pedido, True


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
    agora = datetime.now(UTC)
    if pedido_expirado(pedido, agora):
        recalcular_total_pedido(pedido, session)
        pedido.status = "CANCELADO"
        pedido.atualizado_em = agora
        session.commit()
        raise HTTPException(status_code=409, detail="O pedido expirou por inatividade")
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

    session.add_all(itens)
    recalcular_total_pedido(pedido, session)
    pedido.atualizado_em = datetime.now(UTC)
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

    session.delete(item)
    recalcular_total_pedido(pedido, session)
    pedido.atualizado_em = datetime.now(UTC)
    session.commit()
    return pedido.preco


def confirmar_pedido(pedido_id: int, usuario_id: int, session: Session) -> Pedido:
    pedido = obter_pedido_editavel(pedido_id, usuario_id, session)
    if recalcular_total_pedido(pedido, session) == 0:
        # Mesmo em caso de total antigo inconsistente, mantém o carrinho vazio zerado.
        session.commit()
        raise HTTPException(
            status_code=409, detail="Não é possível confirmar um pedido vazio"
        )
    pedido.status = "CONFIRMADO"
    pedido.atualizado_em = datetime.now(UTC)
    session.commit()
    return pedido


def cancelar_pedido(pedido_id: int, usuario_id: int, session: Session) -> Pedido:
    pedido = obter_pedido_editavel(pedido_id, usuario_id, session)
    recalcular_total_pedido(pedido, session)
    pedido.status = "CANCELADO"
    pedido.atualizado_em = datetime.now(UTC)
    session.commit()
    return pedido
