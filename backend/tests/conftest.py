import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.auth.models import Usuario
from app.database import Base, get_db
from app.main import app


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
    try:
        Base.metadata.create_all(engine)
        yield engine
    finally:
        engine.dispose()


@pytest.fixture
def cliente(banco, monkeypatch):
    def obter_sessao():
        with Session(banco) as sessao:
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
