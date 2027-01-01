"""Garante a consistência dos pedidos pendentes."""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "d8f4a2b91c60"
down_revision: str | Sequence[str] | None = "c7d2e9014a85"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "Pedidos",
        sa.Column(
            "atualizado_em",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
    )
    # Corrige os totais dos carrinhos existentes, inclusive os vazios.
    op.execute("""
        UPDATE "Pedidos" AS p
        SET preco = COALESCE((
            SELECT SUM(i.quantidade * i.preco_unitario)
            FROM itens_pedido AS i WHERE i.pedido_id = p.id
        ), 0)
        WHERE p.status = 'PENDENTE'
    """)
    # Mantém um carrinho por usuário, priorizando o mais recente com itens.
    # Os demais permanecem no histórico, com status CANCELADO.
    op.execute("""
        WITH pendentes AS (
            SELECT p.id, ROW_NUMBER() OVER (
                PARTITION BY p.usuario ORDER BY
                    CASE WHEN EXISTS (SELECT 1 FROM itens_pedido i WHERE i.pedido_id = p.id)
                        THEN 0 ELSE 1 END,
                    p.id DESC
            ) AS posicao
            FROM "Pedidos" p WHERE p.status = 'PENDENTE' AND p.usuario IS NOT NULL
        )
        UPDATE "Pedidos" SET status = 'CANCELADO'
        WHERE id IN (SELECT id FROM pendentes WHERE posicao > 1)
    """)
    op.create_index(
        "uq_pedidos_usuario_pendente",
        "Pedidos",
        ["usuario"],
        unique=True,
        postgresql_where=sa.text("status = 'PENDENTE'"),
        sqlite_where=sa.text("status = 'PENDENTE'"),
    )


def downgrade() -> None:
    # Não reabre pedidos cancelados nem restaura totais incorretos.
    op.drop_index("uq_pedidos_usuario_pendente", table_name="Pedidos")
    op.drop_column("Pedidos", "atualizado_em")
