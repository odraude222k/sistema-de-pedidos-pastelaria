from datetime import timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth.router import criar_token
from app.orders.models import Pedido

ROTA = "/orders/pedido"


def conferir_bloqueio(cliente, banco, token=None):
    headers = {} if token is None else {"Authorization": f"Bearer {token}"}
    resposta = cliente.post(ROTA, headers=headers)

    assert resposta.status_code == 401
    assert resposta.headers["WWW-Authenticate"] == "Bearer"
    with Session(banco) as sessao:
        assert sessao.scalar(select(Pedido.id)) is None


def test_bloqueia_acesso_sem_token(cliente, banco):
    """Confirma que a rota de pedidos exige autenticação."""
    conferir_bloqueio(cliente, banco)


def test_permite_access_token_valido(cliente, banco, tokens_login, usuario_salvo):
    """Confirma que o pedido é criado para o titular do access token."""
    headers = {"Authorization": f"Bearer {tokens_login['access_token']}"}
    resposta = cliente.post(ROTA, headers=headers)

    assert resposta.status_code == 200
    with Session(banco) as sessao:
        pedido = sessao.scalars(select(Pedido)).one()
        assert pedido.usuario == usuario_salvo.id


def test_bloqueia_refresh_token(cliente, banco, tokens_login):
    """Verifica se o refresh token do login é recusado na rota protegida."""
    conferir_bloqueio(cliente, banco, tokens_login["refresh_token"])


def test_bloqueia_access_token_expirado(cliente, banco, usuario_salvo):
    """Confirma que um access token vencido não autoriza pedidos."""
    token = criar_token(usuario_salvo.id, timedelta(minutes=-1), "access")
    conferir_bloqueio(cliente, banco, token)


def test_bloqueia_token_invalido(cliente, banco):
    """Verifica se a rota rejeita um token sem formato JWT."""
    conferir_bloqueio(cliente, banco, "token-invalido")


def test_bloqueia_usuario_desativado_apos_login(
    cliente, banco, tokens_login, usuario_salvo
):
    """Confirma que desativar a conta bloqueia o token emitido no login."""
    token = tokens_login["access_token"]
    with Session(banco) as sessao:
        usuario_salvo.ativo = False
        sessao.add(usuario_salvo)
        sessao.commit()

    conferir_bloqueio(cliente, banco, token)


def test_permite_rota_publica_sem_token(cliente):
    """Confirma que a consulta de saúde da API continua pública."""
    resposta = cliente.get("/health")

    assert resposta.status_code == 200
    assert resposta.json() == {"status": "ok"}
