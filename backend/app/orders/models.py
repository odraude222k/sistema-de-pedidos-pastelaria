from sqlalchemy import Column, Float, ForeignKey, Integer, String

from app.database import Base


class Pedido(Base):
    __tablename__ = "Pedidos"

    # STATUS_PEDIDOS = (
    # ("PENDENTE", "PENDENTE"),
    # ("CANCELADO", "CANCELADO"),
    # ("FINALIZADO", "FINALIZADO")

    id = Column("id", Integer, primary_key=True, autoincrement=True)
    status = Column("status", String)
    usuario = Column("usuario", ForeignKey("usuarios.id"))
    preco = Column("preco", Float)

    def __init__(self, usuario, status="PENDENTE", preco=0):
        self.usuario = usuario
        self.preco = preco
        self.status = status
