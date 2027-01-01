from sqlalchemy import Boolean, Column, Integer, String, Text, UniqueConstraint, true

from app.database import Base


class Categoria(Base):
    __tablename__ = "categorias"

    id = Column(Integer, primary_key=True, autoincrement=True)
    nome = Column(String(120), nullable=False)
    descricao = Column(Text, nullable=True)
    ativo = Column(Boolean, nullable=False, default=True, server_default=true())

    __table_args__ = (UniqueConstraint("nome", name="uq_categorias_nome"),)
