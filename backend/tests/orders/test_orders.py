import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth.models import Usuario
from app.orders.models import Pedido

ROTA = "/orders/pedido"


@pytest.fixture
def headers(tokens_login):
    return {"Authorization": f"Bearer {tokens_login['access_token']}"}


@pytest.fixture
def pedido_salvo(cliente, headers, banco):
    resposta = cliente.post(ROTA, headers=headers)
    assert resposta.status_code == 200

    with Session(banco) as sessao:
        return sessao.scalars(select(Pedido)).one()


def test_criar_pedido_autenticado(cliente, headers):
    """Confirma que a rota retorna 200 para um usuário autenticado."""
    resposta = cliente.post(ROTA, headers=headers)

    assert resposta.status_code == 200


def test_persiste_pedido_no_banco(cliente, headers, banco):
    """Confirma que uma requisição salva exatamente um pedido em uma nova consulta."""
    resposta = cliente.post(ROTA, headers=headers)
    assert resposta.status_code == 200

    with Session(banco) as sessao:
        pedidos = sessao.scalars(select(Pedido)).all()
        assert len(pedidos) == 1


def test_status_inicial_pendente(pedido_salvo):
    """Verifica se o pedido começa com o status PENDENTE."""
    assert pedido_salvo.status == "PENDENTE"


def test_preco_inicial_zero(pedido_salvo):
    """Verifica se o pedido começa com preço zero."""
    assert pedido_salvo.preco == 0


def test_gera_id_automaticamente(pedido_salvo):
    """Confirma que o pedido recebe um ID inteiro positivo sem enviá-lo na criação."""
    assert isinstance(pedido_salvo.id, int)
    assert pedido_salvo.id > 0


def test_proprietario_do_pedido(pedido_salvo, usuario_salvo):
    """Confirma que o pedido pertence ao usuário que fez login."""
    assert pedido_salvo.usuario == usuario_salvo.id


def test_ignora_id_de_outro_usuario(cliente, banco, usuario_salvo, dados_usuario):
    """Confirma que o titular do token prevalece sobre o ID enviado no corpo."""
    credenciais = {"email": "bruno@example.com", "senha": dados_usuario["senha"]}
    cadastro = cliente.post("/auth/criar_conta", json={"nome": "Bruno", **credenciais})
    assert cadastro.status_code == 201
    login = cliente.post("/auth/login", json=credenciais)
    assert login.status_code == 200

    resposta = cliente.post(
        ROTA,
        headers={"Authorization": f"Bearer {login.json()['access_token']}"},
        json={"usuario": usuario_salvo.id},
    )
    assert resposta.status_code == 200

    with Session(banco) as sessao:
        consulta = select(Usuario.id).where(Usuario.email == credenciais["email"])
        id_autenticado = sessao.scalars(consulta).one()
        pedido = sessao.scalars(select(Pedido)).one()
        assert pedido.usuario == id_autenticado
        assert pedido.usuario != usuario_salvo.id


def test_reutiliza_pedido_pendente(cliente, headers, banco):
    """Verifica se duas criações reutilizam o mesmo carrinho pendente."""
    primeira = cliente.post(ROTA, headers=headers)
    segunda = cliente.post(ROTA, headers=headers)
    assert primeira.status_code == segunda.status_code == 200
    assert primeira.json()["id"] == segunda.json()["id"]
    with Session(banco) as sessao:
        ids = sessao.scalars(select(Pedido.id)).all()
        assert ids == [primeira.json()["id"]]
