"""Cria itens de pedido e ajusta o preço total para decimal."""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "c7d2e9014a85"
down_revision: str | Sequence[str] | None = "b9e3a6f125d4"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute('UPDATE "Pedidos" SET preco = 0 WHERE preco IS NULL')
    op.alter_column(
        "Pedidos",
        "preco",
        existing_type=sa.Float(),
        type_=sa.Numeric(18, 2),
        nullable=False,
        server_default=sa.text("0"),
        postgresql_using="round(preco::numeric, 2)",
    )
    op.create_check_constraint("ck_pedidos_preco_nao_negativo", "Pedidos", "preco >= 0")
    op.create_table(
        "itens_pedido",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("pedido_id", sa.Integer(), nullable=False),
        sa.Column("produto_id", sa.Integer(), nullable=False),
        sa.Column(
            "quantidade", sa.Integer(), server_default=sa.text("1"), nullable=False
        ),
        sa.Column("preco_unitario", sa.Numeric(10, 2), nullable=False),
        sa.Column("observacao", sa.Text(), nullable=True),
        sa.CheckConstraint(
            "quantidade >= 1 AND quantidade <= 1000", name="ck_itens_pedido_quantidade"
        ),
        sa.CheckConstraint(
            "preco_unitario >= 0", name="ck_itens_pedido_preco_nao_negativo"
        ),
        sa.ForeignKeyConstraint(
            ["pedido_id"], ["Pedidos.id"], name="fk_itens_pedido_pedido_id"
        ),
        sa.ForeignKeyConstraint(
            ["produto_id"], ["produtos.id"], name="fk_itens_pedido_produto_id"
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_itens_pedido_pedido_id", "itens_pedido", ["pedido_id"])
    op.create_index("ix_itens_pedido_produto_id", "itens_pedido", ["produto_id"])


def downgrade() -> None:
    op.drop_table("itens_pedido")
    op.drop_constraint("ck_pedidos_preco_nao_negativo", "Pedidos", type_="check")
    op.alter_column(
        "Pedidos",
        "preco",
        existing_type=sa.Numeric(18, 2),
        type_=sa.Float(),
        nullable=True,
        server_default=None,
        postgresql_using="preco::double precision",
    )
