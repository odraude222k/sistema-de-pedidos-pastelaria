"""Cria categorias e vincula produtos."""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "b9e3a6f125d4"
down_revision: str | Sequence[str] | None = "f4c19ab62d83"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "categorias",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("nome", sa.String(120), nullable=False),
        sa.Column("descricao", sa.Text(), nullable=True),
        sa.Column("ativo", sa.Boolean(), server_default=sa.true(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("nome", name="uq_categorias_nome"),
    )
    op.add_column("produtos", sa.Column("categoria_id", sa.Integer(), nullable=True))

    # Preserva produtos cadastrados antes da introdução das categorias.
    op.execute(
        "INSERT INTO categorias (nome) SELECT 'Sem categoria' "
        "WHERE EXISTS (SELECT 1 FROM produtos)"
    )
    op.execute(
        "UPDATE produtos SET categoria_id = "
        "(SELECT id FROM categorias WHERE nome = 'Sem categoria')"
    )
    op.alter_column(
        "produtos", "categoria_id", existing_type=sa.Integer(), nullable=False
    )
    op.create_foreign_key(
        "fk_produtos_categoria_id", "produtos", "categorias", ["categoria_id"], ["id"]
    )
    op.create_index("ix_produtos_categoria_id", "produtos", ["categoria_id"])


def downgrade() -> None:
    op.drop_index("ix_produtos_categoria_id", table_name="produtos")
    op.drop_constraint("fk_produtos_categoria_id", "produtos", type_="foreignkey")
    op.drop_column("produtos", "categoria_id")
    op.drop_table("categorias")
