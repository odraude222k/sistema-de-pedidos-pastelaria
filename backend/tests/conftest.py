from datetime import timedelta
from decimal import Decimal

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event, select
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.auth.models import Usuario
from app.auth.router import criar_token
from app.categories.models import Categoria
from app.core.security import gerar_hash_senha
from app.database import Base, get_db
from app.main import app
from app.products.models import Produto


@pytest.fixture
def dados_usuario():
    return {"nome": "Ana Silva", "email": "ana@example.com", "senha": "SenhaTeste123!"}


@pytest.fixture
def banco():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    @event.listens_for(engine, "connect")
    def habilitar_chaves_estrangeiras(conexao, _):
        conexao.execute("PRAGMA foreign_keys=ON")

    try:
        Base.metadata.create_all(engine)
        yield engine
    finally:
        engine.dispose()


@pytest.fixture
def cliente(banco, monkeypatch):
    def obter_sessao():
        with Session(banco, autoflush=False, expire_on_commit=False) as sessao:
            yield sessao

    monkeypatch.setitem(app.dependency_overrides, get_db, obter_sessao)
    with TestClient(app) as client:
        yield client


@pytest.fixture
def usuario_salvo(cliente, banco, dados_usuario):
    resposta = cliente.post("/auth/criar_conta", json=dados_usuario)
    assert resposta.status_code == 201

    with Session(banco) as sessao:
        consulta = select(Usuario).where(Usuario.email == dados_usuario["email"])
        return sessao.scalars(consulta).one()


@pytest.fixture
def tokens_login(cliente, usuario_salvo, dados_usuario):
    credenciais = {"email": usuario_salvo.email, "senha": dados_usuario["senha"]}
    resposta = cliente.post("/auth/login", json=credenciais)
    assert resposta.status_code == 200
    return resposta.json()


@pytest.fixture
def headers_cliente(tokens_login):
    return {"Authorization": f"Bearer {tokens_login['access_token']}"}


@pytest.fixture
def headers_admin(banco):
    with Session(banco) as sessao:
        admin = Usuario(
            nome="Administrador",
            email="admin@example.com",
            senha=gerar_hash_senha("SenhaTeste123!"),
            admin=True,
        )
        sessao.add(admin)
        sessao.commit()
        token = criar_token(admin.id, timedelta(minutes=30), "access")
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def categoria_id(banco):
    with Session(banco) as sessao:
        categoria = Categoria(nome="Pastéis salgados")
        sessao.add(categoria)
        sessao.commit()
        return categoria.id


@pytest.fixture
def produto_id(banco, categoria_id):
    with Session(banco) as sessao:
        produto = Produto(
            nome="Pastel de carne", preco=Decimal("12.50"), categoria_id=categoria_id
        )
        sessao.add(produto)
        sessao.commit()
        return produto.id
