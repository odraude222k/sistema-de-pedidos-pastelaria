from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.orders.models import ItemPedido, Pedido
from app.orders.services import PRAZO_PEDIDO_PENDENTE


@pytest.fixture
def pedido_id(cliente, headers_cliente):
    resposta = cliente.post("/orders/pedido", headers=headers_cliente)
    assert resposta.status_code == 200
    return resposta.json()["id"]


def adicionar_item(cliente, headers, pedido_id, produto_id, quantidade=1):
    resposta = cliente.post(
        f"/orders/{pedido_id}/items",
        headers=headers,
        json={"produto_id": produto_id, "quantidade": quantidade},
    )
    assert resposta.status_code == 201
    return resposta.json()["item"]["id"]


def alterar_preco_pedido(banco, pedido_id, preco):
    with Session(banco) as sessao:
        sessao.get(Pedido, pedido_id).preco = Decimal(preco)
        sessao.commit()


def expirar_pedido(banco, pedido_id):
    with Session(banco) as sessao:
        sessao.get(Pedido, pedido_id).atualizado_em = (
            datetime.now(UTC) - PRAZO_PEDIDO_PENDENTE - timedelta(seconds=1)
        )
        sessao.commit()


@pytest.mark.parametrize("preco_incorreto", ["0.01", "999.99"])
def test_inclusao_individual_recalcula_total(
    cliente, headers_cliente, banco, pedido_id, produto_id, preco_incorreto
):
    adicionar_item(cliente, headers_cliente, pedido_id, produto_id, 2)
    alterar_preco_pedido(banco, pedido_id, preco_incorreto)
    adicionar_item(cliente, headers_cliente, pedido_id, produto_id, 3)
    with Session(banco) as sessao:
        pedido = sessao.get(Pedido, pedido_id)
        assert pedido.preco == Decimal("62.50")
        assert len(pedido.itens) == 2


def test_inclusao_em_lote_recalcula_total(
    cliente, headers_cliente, banco, pedido_id, produto_id
):
    adicionar_item(cliente, headers_cliente, pedido_id, produto_id)
    alterar_preco_pedido(banco, pedido_id, "999.99")
    resposta = cliente.post(
        f"/orders/{pedido_id}/items/batch",
        headers=headers_cliente,
        json={
            "itens": [
                {"produto_id": produto_id},
                {"produto_id": produto_id, "quantidade": 2},
            ]
        },
    )
    assert resposta.status_code == 201
    assert Decimal(resposta.json()["preco_pedido"]) == Decimal("50.00")
    with Session(banco) as sessao:
        assert sessao.get(Pedido, pedido_id).preco == Decimal("50.00")


def test_remocao_recalcula_itens_restantes(
    cliente, headers_cliente, banco, pedido_id, produto_id
):
    item_id = adicionar_item(cliente, headers_cliente, pedido_id, produto_id, 2)
    outro_id = adicionar_item(cliente, headers_cliente, pedido_id, produto_id, 3)
    alterar_preco_pedido(banco, pedido_id, "100.00")
    resposta = cliente.delete(
        f"/orders/{pedido_id}/items/{item_id}", headers=headers_cliente
    )
    assert resposta.status_code == 200
    assert Decimal(resposta.json()["preco_pedido"]) == Decimal("37.50")
    with Session(banco) as sessao:
        pedido = sessao.get(Pedido, pedido_id)
        assert [item.id for item in pedido.itens] == [outro_id]
        assert pedido.preco == Decimal("37.50")


def test_limite_total_desfaz_inclusao(
    cliente, headers_cliente, banco, pedido_id, produto_id, monkeypatch
):
    adicionar_item(cliente, headers_cliente, pedido_id, produto_id)
    monkeypatch.setattr("app.orders.services.LIMITE_PRECO_PEDIDO", Decimal("20.00"))
    resposta = cliente.post(
        f"/orders/{pedido_id}/items",
        headers=headers_cliente,
        json={"produto_id": produto_id},
    )
    assert resposta.status_code == 409
    with Session(banco) as sessao:
        pedido = sessao.get(Pedido, pedido_id)
        assert pedido.preco == Decimal("12.50")
        assert len(pedido.itens) == 1


def test_reutiliza_pedido_vazio_corrigindo_total(
    cliente, headers_cliente, banco, pedido_id
):
    alterar_preco_pedido(banco, pedido_id, "90.00")
    resposta = cliente.post("/orders/pedido", headers=headers_cliente)
    assert resposta.status_code == 200
    assert resposta.json()["id"] == pedido_id
    with Session(banco) as sessao:
        assert sessao.get(Pedido, pedido_id).preco == Decimal("0.00")


def test_bloqueia_confirmacao_vazia_mesmo_com_total_incorreto(
    cliente, headers_cliente, banco, pedido_id
):
    alterar_preco_pedido(banco, pedido_id, "99.00")
    resposta = cliente.post(f"/orders/{pedido_id}/confirmar", headers=headers_cliente)
    assert resposta.status_code == 409
    with Session(banco) as sessao:
        pedido = sessao.get(Pedido, pedido_id)
        assert pedido.status == "PENDENTE"
        assert pedido.preco == Decimal("0.00")


def test_confirma_pedido_recalculando_total_e_libera_novo(
    cliente, headers_cliente, banco, pedido_id, produto_id
):
    item_id = adicionar_item(cliente, headers_cliente, pedido_id, produto_id, 2)
    alterar_preco_pedido(banco, pedido_id, "0.01")
    resposta = cliente.post(f"/orders/{pedido_id}/confirmar", headers=headers_cliente)
    assert resposta.status_code == 200
    assert resposta.json()["status"] == "CONFIRMADO"
    assert Decimal(resposta.json()["preco_pedido"]) == Decimal("25.00")
    assert (
        cliente.delete(
            f"/orders/{pedido_id}/items/{item_id}", headers=headers_cliente
        ).status_code
        == 409
    )
    assert (
        cliente.post(
            f"/orders/{pedido_id}/confirmar", headers=headers_cliente
        ).status_code
        == 409
    )
    novo = cliente.post("/orders/pedido", headers=headers_cliente)
    assert novo.status_code == 200
    assert novo.json()["id"] != pedido_id
    with Session(banco) as sessao:
        assert sessao.get(Pedido, pedido_id).status == "CONFIRMADO"
        assert sessao.get(Pedido, novo.json()["id"]).preco == Decimal("0.00")


def test_produto_gratuito_pode_ser_cadastrado_e_confirmado(
    cliente, headers_cliente, headers_admin, categoria_id, pedido_id, banco
):
    produto = cliente.post(
        "/products",
        headers=headers_admin,
        json={"categoria_id": categoria_id, "nome": "Brinde", "preco": "0.00"},
    )
    assert produto.status_code == 201
    adicionar_item(cliente, headers_cliente, pedido_id, produto.json()["id"])
    resposta = cliente.post(f"/orders/{pedido_id}/confirmar", headers=headers_cliente)
    assert resposta.status_code == 200
    assert resposta.json()["status"] == "CONFIRMADO"
    assert Decimal(resposta.json()["preco_pedido"]) == Decimal("0.00")
    with Session(banco) as sessao:
        pedido = sessao.get(Pedido, pedido_id)
        assert len(pedido.itens) == 1
        assert pedido.itens[0].preco_unitario == Decimal("0.00")


def test_pedido_expirado_e_cancelado_ao_criar_novo(
    cliente, headers_cliente, banco, pedido_id, produto_id
):
    item = adicionar_item(cliente, headers_cliente, pedido_id, produto_id)
    expirar_pedido(banco, pedido_id)
    novo = cliente.post("/orders/pedido", headers=headers_cliente)
    assert novo.status_code == 200
    assert novo.json()["id"] != pedido_id
    with Session(banco) as sessao:
        assert sessao.get(Pedido, pedido_id).status == "CANCELADO"
        assert sessao.get(ItemPedido, item) is not None
        pendentes = sessao.scalars(
            select(Pedido).where(Pedido.status == "PENDENTE")
        ).all()
        assert [p.id for p in pendentes] == [novo.json()["id"]]


def test_pedido_expirado_nao_pode_receber_itens(
    cliente, headers_cliente, banco, pedido_id, produto_id
):
    expirar_pedido(banco, pedido_id)
    resposta = cliente.post(
        f"/orders/{pedido_id}/items",
        headers=headers_cliente,
        json={"produto_id": produto_id},
    )
    assert resposta.status_code == 409
    with Session(banco) as sessao:
        pedido = sessao.get(Pedido, pedido_id)
        assert pedido.status == "CANCELADO"
        assert pedido.itens == []
        assert pedido.preco == Decimal("0.00")


def test_cancelamento_libera_novo_pedido(
    cliente, headers_cliente, banco, pedido_id, produto_id
):
    item = adicionar_item(cliente, headers_cliente, pedido_id, produto_id)
    resposta = cliente.post(f"/orders/{pedido_id}/cancelar", headers=headers_cliente)
    assert resposta.status_code == 200
    assert resposta.json()["status"] == "CANCELADO"
    novo = cliente.post("/orders/pedido", headers=headers_cliente)
    assert novo.json()["id"] != pedido_id
    with Session(banco) as sessao:
        assert sessao.get(Pedido, pedido_id).status == "CANCELADO"
        assert sessao.get(ItemPedido, item) is not None


@pytest.mark.parametrize("acao", ["confirmar", "cancelar"])
def test_status_exige_autenticacao_e_propriedade(
    cliente, headers_admin, banco, pedido_id, acao
):
    rota = f"/orders/{pedido_id}/{acao}"
    assert cliente.post(rota).status_code == 401
    assert cliente.post(rota, headers=headers_admin).status_code == 404
    with Session(banco) as sessao:
        assert sessao.get(Pedido, pedido_id).status == "PENDENTE"


def test_banco_impede_dois_pedidos_pendentes_do_mesmo_usuario(
    banco, pedido_id, usuario_salvo
):
    with Session(banco) as sessao:
        sessao.add(Pedido(usuario=usuario_salvo.id))
        with pytest.raises(IntegrityError):
            sessao.commit()
