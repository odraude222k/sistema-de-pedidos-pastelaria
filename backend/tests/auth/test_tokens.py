from datetime import UTC, datetime, timedelta

import pytest
from jose import jwt
from sqlalchemy.orm import Session

from app.auth.router import criar_token, verificar_token
from app.config import settings

DURACAO = timedelta(minutes=5)


def conferir_rejeicao(cliente, token):
    resposta = cliente.post("/auth/refresh", json={"refresh_token": token})

    assert resposta.status_code == 401
    assert resposta.headers["WWW-Authenticate"] == "Bearer"


@pytest.mark.parametrize("tipo", ["access", "refresh"])
def test_criar_token_valido(banco, usuario_salvo, tipo):
    """Confirma que cada tipo de token identifica o usuário correto."""
    token = criar_token(usuario_salvo.id, DURACAO, tipo)

    with Session(banco) as sessao:
        usuario = verificar_token(token, sessao, tipo_esperado=tipo)
        assert usuario.id == usuario_salvo.id


def test_rejeita_token_expirado(cliente, usuario_salvo):
    """Verifica se a API rejeita um token que já expirou."""
    token = criar_token(usuario_salvo.id, timedelta(minutes=-1), "refresh")

    conferir_rejeicao(cliente, token)


def test_rejeita_token_invalido(cliente):
    """Verifica se a API rejeita uma string sem formato JWT."""
    conferir_rejeicao(cliente, "token-invalido")


@pytest.mark.parametrize("campo", ["sub", "exp"])
def test_rejeita_token_sem_campo_obrigatorio(cliente, usuario_salvo, campo):
    """Verifica se a API rejeita um JWT assinado sem titular ou sem expiração."""
    payload = {
        "sub": str(usuario_salvo.id),
        "exp": datetime.now(UTC) + DURACAO,
        "tipo": "refresh",
    }
    del payload[campo]
    token = jwt.encode(payload, settings.secret_key, algorithm=settings.algorithm)

    conferir_rejeicao(cliente, token)


def test_rejeita_token_de_usuario_inexistente(cliente):
    """Confirma que um token assinado é recusado quando não há usuário no banco."""
    token = criar_token(1, DURACAO, "refresh")

    conferir_rejeicao(cliente, token)


def test_rejeita_token_de_usuario_inativo(cliente, banco, usuario_salvo):
    """Confirma que desativar a conta impede o uso de um token emitido antes."""
    token = criar_token(usuario_salvo.id, DURACAO, "refresh")
    with Session(banco) as sessao:
        usuario_salvo.ativo = False
        sessao.add(usuario_salvo)
        sessao.commit()

    conferir_rejeicao(cliente, token)


def test_rejeita_token_de_tipo_incorreto(cliente, usuario_salvo):
    """Verifica se a rota de renovação recusa um access token válido."""
    token = criar_token(usuario_salvo.id, DURACAO, "access")

    conferir_rejeicao(cliente, token)
