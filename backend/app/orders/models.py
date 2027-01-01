from datetime import UTC, datetime
from decimal import Decimal

from sqlalchemy import (
    CheckConstraint,
    Column,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    func,
    text,
)
from sqlalchemy.orm import relationship

from app.database import Base
from app.products.models import Produto


class Pedido(Base):
    __tablename__ = "Pedidos"

    # STATUS_PEDIDOS = (
    # ("PENDENTE", "PENDENTE"),
    # ("CANCELADO", "CANCELADO"),
    # ("FINALIZADO", "FINALIZADO")

    id = Column("id", Integer, primary_key=True, autoincrement=True)
    status = Column("status", String)
    usuario = Column("usuario", ForeignKey("usuarios.id"))
    preco = Column(
        Numeric(18, 2),
        nullable=False,
        default=Decimal("0.00"),
        server_default=text("0"),
    )
    atualizado_em = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        default=lambda: datetime.now(UTC),
        onupdate=func.now(),
    )
    itens = relationship("ItemPedido", back_populates="pedido")

    __table_args__ = (
        CheckConstraint("preco >= 0", name="ck_pedidos_preco_nao_negativo"),
        Index(
            "uq_pedidos_usuario_pendente",
            "usuario",
            unique=True,
            postgresql_where=text("status = 'PENDENTE'"),
            sqlite_where=text("status = 'PENDENTE'"),
        ),
    )

    def __init__(self, usuario, status="PENDENTE", preco=Decimal("0.00")):
        self.usuario = usuario
        self.preco = preco
        self.status = status


class ItemPedido(Base):
    __tablename__ = "itens_pedido"

    id = Column(Integer, primary_key=True, autoincrement=True)

    pedido_id = Column(
        ForeignKey("Pedidos.id", name="fk_itens_pedido_pedido_id"),
        nullable=False,
        index=True,
    )

    produto_id = Column(
        ForeignKey("produtos.id", name="fk_itens_pedido_produto_id"),
        nullable=False,
        index=True,
    )

    quantidade = Column(Integer, nullable=False, default=1, server_default=text("1"))

    preco_unitario = Column(Numeric(10, 2), nullable=False)

    observacao = Column(Text, nullable=True)

    pedido = relationship(Pedido, back_populates="itens")
    produto = relationship(Produto)

    __table_args__ = (
        CheckConstraint(
            "quantidade >= 1 AND quantidade <= 1000", name="ck_itens_pedido_quantidade"
        ),
        CheckConstraint(
            "preco_unitario >= 0", name="ck_itens_pedido_preco_nao_negativo"
        ),
    )

    @property
    def preco_total(self):
        return self.quantidade * self.preco_unitario
