from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from threading import Barrier

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.orders.models import Pedido


@pytest.fixture
def simultaneas(cliente, headers_cliente):
    def executar(chamadas):
        barreira = Barrier(len(chamadas))

        def enviar(chamada):
            metodo, caminho, dados = chamada
            barreira.wait(timeout=10)
            return cliente.request(
                metodo, f"/orders/{caminho}", headers=headers_cliente, json=dados
            )

        with ThreadPoolExecutor(max_workers=len(chamadas)) as pool:
            return list(pool.map(enviar, chamadas))

    return executar


def criar_pedido(simultaneas, banco):
    respostas = simultaneas([("POST", "pedido", None)] * 10)
    assert all(r.status_code == 200 for r in respostas)
    ids = {r.json()["id"] for r in respostas}
    with Session(banco) as sessao:
        pendente = sessao.scalars(
            select(Pedido.id).where(Pedido.status == "PENDENTE")
        ).one()
    assert ids == {pendente}
    return pendente


def test_criacao_simultanea_substitui_expirado_uma_vez(simultaneas, banco):
    antigo = criar_pedido(simultaneas, banco)
    with Session(banco) as sessao:
        sessao.get(Pedido, antigo).atualizado_em = datetime.now(UTC) - timedelta(
            hours=25
        )
        sessao.commit()

    assert criar_pedido(simultaneas, banco) != antigo
    with Session(banco) as sessao:
        assert sessao.get(Pedido, antigo).status == "CANCELADO"


def verificar_total(banco, pedido_id):
    with Session(banco) as sessao:
        pedido = sessao.get(Pedido, pedido_id)
        assert pedido.preco == Decimal("250.00")
        assert len(pedido.itens) == 10
        return {item.id for item in pedido.itens}


def test_inclusoes_e_remocoes_simultaneas(simultaneas, banco, produto_id):
    pedido = criar_pedido(simultaneas, banco)
    incluir = ("POST", f"{pedido}/items", {"produto_id": produto_id, "quantidade": 2})
    respostas = simultaneas([incluir] * 10)
    assert all(r.status_code == 201 for r in respostas)
    ids = verificar_total(banco, pedido)

    removidos = sorted(ids)[:5]
    excluir = [("DELETE", f"{pedido}/items/{item}", None) for item in removidos]
    respostas = simultaneas(excluir + [incluir] * 5)
    assert [r.status_code for r in respostas] == [200] * 5 + [201] * 5
    restantes = verificar_total(banco, pedido)
    assert restantes & ids == ids.difference(removidos)


def test_confirmacao_e_cancelamento_simultaneos(
    simultaneas, banco, produto_id, cliente, headers_cliente
):
    pedido = criar_pedido(simultaneas, banco)
    resposta = cliente.post(
        f"/orders/{pedido}/items",
        headers=headers_cliente,
        json={"produto_id": produto_id, "quantidade": 1},
    )
    assert resposta.status_code == 201

    respostas = simultaneas(
        [
            ("POST", f"{pedido}/confirmar", None),
            ("POST", f"{pedido}/cancelar", None),
        ]
        * 5
    )
    assert sorted(r.status_code for r in respostas) == [200] + [409] * 9
    sucesso = next(r for r in respostas if r.status_code == 200)
    esperado = (
        "CONFIRMADO" if sucesso.request.url.path.endswith("/confirmar") else "CANCELADO"
    )
    with Session(banco) as sessao:
        encerrado = sessao.get(Pedido, pedido)
        assert encerrado.status == esperado
        assert encerrado.preco == Decimal("12.50")
        assert len(encerrado.itens) == 1
    assert criar_pedido(simultaneas, banco) != pedido
