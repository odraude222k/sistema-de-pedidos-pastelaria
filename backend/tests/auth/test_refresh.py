from datetime import UTC, datetime, timedelta

from jose import jwt
from sqlalchemy.orm import Session

from app.auth.router import criar_token
from app.config import settings

ROTA = "/auth/refresh"


def conferir_rejeicao(cliente, token):
    resposta = cliente.post(ROTA, json={"refresh_token": token})

    assert resposta.status_code == 401
    assert "access_token" not in resposta.json()


def test_renova_com_refresh_token_valido(cliente, tokens_login):
    """Confirma que a API aceita o refresh token recebido no login."""
    resposta = cliente.post(ROTA, json={"refresh_token": tokens_login["refresh_token"]})

    assert resposta.status_code == 200
    assert resposta.json()["token_type"] == "Bearer"
    assert resposta.json()["access_token"]


def test_rejeita_renovacao_com_access_token(cliente, tokens_login):
    """Confirma que o access token do login não permite renovar a sessão."""
    conferir_rejeicao(cliente, tokens_login["access_token"])


def test_rejeita_refresh_token_expirado(cliente, usuario_salvo):
    """Verifica se a API recusa a renovação após a expiração do token."""
    token = criar_token(usuario_salvo.id, timedelta(minutes=-1), "refresh")

    conferir_rejeicao(cliente, token)


def test_rejeita_refresh_token_invalido(cliente, usuario_salvo):
    """Verifica se a API rejeita um token assinado com uma chave diferente."""
    payload = {
        "sub": str(usuario_salvo.id),
        "tipo": "refresh",
        "exp": datetime.now(UTC) + timedelta(minutes=5),
    }
    token = jwt.encode(payload, "outra-chave-de-teste", algorithm=settings.algorithm)

    conferir_rejeicao(cliente, token)


def test_rejeita_renovacao_sem_token(cliente):
    """Confirma que a API indica a ausência do campo refresh_token."""
    resposta = cliente.post(ROTA, json={})

    assert resposta.status_code == 422
    assert resposta.json()["detail"][0]["loc"] == ["body", "refresh_token"]


def test_rejeita_renovacao_de_usuario_inativo(
    cliente, banco, usuario_salvo, tokens_login
):
    """Confirma que desativar a conta após o login impede a renovação."""
    with Session(banco) as sessao:
        usuario_salvo.ativo = False
        sessao.add(usuario_salvo)
        sessao.commit()

    conferir_rejeicao(cliente, tokens_login["refresh_token"])


def test_access_token_renovado_e_valido(cliente, usuario_salvo, tokens_login):
    """Valida assinatura, expiração, tipo e titular do access token retornado."""
    resposta = cliente.post(ROTA, json={"refresh_token": tokens_login["refresh_token"]})
    assert resposta.status_code == 200

    payload = jwt.decode(
        resposta.json()["access_token"],
        settings.secret_key,
        algorithms=[settings.algorithm],
        options={"require_exp": True, "require_sub": True},
    )
    assert payload["tipo"] == "access"
    assert payload["sub"] == str(usuario_salvo.id)
    assert payload["exp"] > datetime.now(UTC).timestamp()
