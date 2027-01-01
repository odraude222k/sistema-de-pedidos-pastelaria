from decimal import Decimal

import pytest
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.categories.models import Categoria
from app.orders.models import ItemPedido, Pedido
from app.products.models import Produto


@pytest.fixture
def pedido_id(cliente, headers_cliente):
    resposta = cliente.post("/orders/pedido", headers=headers_cliente)
    assert resposta.status_code == 200
    return resposta.json()["id"]


@pytest.fixture
def rota(pedido_id):
    return f"/orders/{pedido_id}/items"


@pytest.fixture
def produtos_categorias(banco, produto_id):
    with Session(banco) as sessao:
        bebidas = Categoria(nome="Bebidas")
        doces = Categoria(nome="Pastéis doces")
        bebida = Produto(nome="Suco", preco=Decimal("6.00"), categoria=bebidas)
        doce = Produto(
            nome="Pastel de chocolate", preco=Decimal("9.50"), categoria=doces
        )
        sessao.add_all([bebida, doce])
        sessao.commit()
        return [produto_id, bebida.id, doce.id]


def verificar_pedido_vazio(banco, pedido_id):
    with Session(banco) as sessao:
        assert (
            sessao.scalar(
                select(ItemPedido.id).where(ItemPedido.pedido_id == pedido_id)
            )
            is None
        )
        assert sessao.get(Pedido, pedido_id).preco == Decimal("0.00")


@pytest.fixture
def item_id(cliente, headers_cliente, rota, produto_id):
    resposta = cliente.post(
        rota, headers=headers_cliente, json={"produto_id": produto_id, "quantidade": 2}
    )
    assert resposta.status_code == 201
    return resposta.json()["item"]["id"]


def test_remove_item_e_atualiza_total(
    cliente, headers_cliente, rota, produtos_categorias, pedido_id, banco
):
    pastel, bebida, _ = produtos_categorias
    inclusao = cliente.post(
        f"{rota}/batch",
        headers=headers_cliente,
        json={
            "itens": [{"produto_id": pastel, "quantidade": 2}, {"produto_id": bebida}]
        },
    )
    assert inclusao.status_code == 201
    item_id = inclusao.json()["itens"][0]["id"]
    resposta = cliente.delete(f"{rota}/{item_id}", headers=headers_cliente)
    assert resposta.status_code == 200
    assert resposta.json()["item_id"] == item_id
    assert resposta.json()["pedido_id"] == pedido_id
    assert Decimal(resposta.json()["preco_pedido"]) == Decimal("6.00")
    with Session(banco) as sessao:
        pedido = sessao.get(Pedido, pedido_id)
        assert pedido.preco == Decimal("6.00")
        assert [item.produto_id for item in pedido.itens] == [bebida]
        assert sessao.get(ItemPedido, item_id) is None
        assert sessao.get(Produto, pastel) is not None


def test_remove_ultimo_item_e_nao_desconta_duas_vezes(
    cliente, headers_cliente, rota, item_id, pedido_id, banco
):
    resposta = cliente.delete(f"{rota}/{item_id}", headers=headers_cliente)
    assert resposta.status_code == 200
    assert Decimal(resposta.json()["preco_pedido"]) == Decimal("0.00")
    assert (
        cliente.delete(f"{rota}/{item_id}", headers=headers_cliente).status_code == 404
    )
    verificar_pedido_vazio(banco, pedido_id)


def test_remove_apenas_item_selecionado_pelo_preco_historico(
    cliente, headers_cliente, headers_admin, rota, item_id, produto_id, pedido_id, banco
):
    assert (
        cliente.patch(
            f"/products/{produto_id}", headers=headers_admin, json={"preco": "15.00"}
        ).status_code
        == 200
    )
    inclusao = cliente.post(
        rota, headers=headers_cliente, json={"produto_id": produto_id}
    )
    assert inclusao.status_code == 201
    outro_item_id = inclusao.json()["item"]["id"]
    assert (
        cliente.delete(f"/products/{produto_id}", headers=headers_admin).status_code
        == 204
    )

    resposta = cliente.delete(f"{rota}/{item_id}", headers=headers_cliente)
    assert resposta.status_code == 200
    assert Decimal(resposta.json()["preco_pedido"]) == Decimal("15.00")
    with Session(banco) as sessao:
        pedido = sessao.get(Pedido, pedido_id)
        assert [item.id for item in pedido.itens] == [outro_item_id]
        assert pedido.preco == Decimal("15.00")


def test_bloqueia_remocao_sem_token_e_por_outro_usuario(
    cliente, headers_admin, rota, item_id, pedido_id, banco
):
    assert cliente.delete(f"{rota}/{item_id}").status_code == 401
    assert cliente.delete(f"{rota}/{item_id}", headers=headers_admin).status_code == 404
    with Session(banco) as sessao:
        assert sessao.get(ItemPedido, item_id) is not None
        assert sessao.get(Pedido, pedido_id).preco == Decimal("25.00")


def test_bloqueia_remocao_item_de_outro_pedido_do_mesmo_usuario(
    cliente, headers_cliente, item_id, pedido_id, banco
):
    assert (
        cliente.post(
            f"/orders/{pedido_id}/confirmar", headers=headers_cliente
        ).status_code
        == 200
    )
    segundo_pedido = cliente.post("/orders/pedido", headers=headers_cliente).json()[
        "id"
    ]
    resposta = cliente.delete(
        f"/orders/{segundo_pedido}/items/{item_id}", headers=headers_cliente
    )
    assert resposta.status_code == 404
    verificar_pedido_vazio(banco, segundo_pedido)
    with Session(banco) as sessao:
        assert sessao.get(ItemPedido, item_id).pedido_id == pedido_id
        assert sessao.get(Pedido, pedido_id).preco == Decimal("25.00")


@pytest.mark.parametrize(
    "status", ["CONFIRMADO", "EM_PREPARACAO", "FINALIZADO", "CANCELADO"]
)
def test_bloqueia_remocao_de_pedido_nao_pendente(
    cliente, headers_cliente, rota, item_id, pedido_id, banco, status
):
    with Session(banco) as sessao:
        sessao.get(Pedido, pedido_id).status = status
        sessao.commit()
    assert (
        cliente.delete(f"{rota}/{item_id}", headers=headers_cliente).status_code == 409
    )
    with Session(banco) as sessao:
        assert sessao.get(ItemPedido, item_id) is not None
        assert sessao.get(Pedido, pedido_id).preco == Decimal("25.00")


def test_remocao_pedido_ou_item_inexistente(
    cliente, headers_cliente, rota, item_id, pedido_id, banco
):
    assert cliente.delete(f"{rota}/99999", headers=headers_cliente).status_code == 404
    assert (
        cliente.delete(
            f"/orders/99999/items/{item_id}", headers=headers_cliente
        ).status_code
        == 404
    )
    with Session(banco) as sessao:
        assert sessao.get(ItemPedido, item_id) is not None
        assert sessao.get(Pedido, pedido_id).preco == Decimal("25.00")


def test_corrige_total_inconsistente_ao_remover_ultimo_item(
    cliente, headers_cliente, rota, item_id, pedido_id, banco
):
    with Session(banco) as sessao:
        sessao.get(Pedido, pedido_id).preco = Decimal("1.00")
        sessao.commit()
    resposta = cliente.delete(f"{rota}/{item_id}", headers=headers_cliente)
    assert resposta.status_code == 200
    assert Decimal(resposta.json()["preco_pedido"]) == Decimal("0.00")
    verificar_pedido_vazio(banco, pedido_id)


def test_adiciona_produtos_de_categorias_distintas_individualmente(
    cliente, headers_cliente, rota, produtos_categorias, pedido_id, banco
):
    for produto_id in produtos_categorias:
        resposta = cliente.post(
            rota, headers=headers_cliente, json={"produto_id": produto_id}
        )
        assert resposta.status_code == 201
    assert Decimal(resposta.json()["preco_pedido"]) == Decimal("28.00")
    with Session(banco) as sessao:
        pedido = sessao.get(Pedido, pedido_id)
        assert len(pedido.itens) == 3
        assert len({item.produto.categoria_id for item in pedido.itens}) == 3
        assert pedido.preco == Decimal("28.00")


def test_adiciona_produtos_de_categorias_distintas_em_lote(
    cliente, headers_cliente, rota, produtos_categorias, pedido_id, banco
):
    pastel, bebida, doce = produtos_categorias
    resposta = cliente.post(
        f"{rota}/batch",
        headers=headers_cliente,
        json={
            "itens": [
                {"produto_id": pastel, "quantidade": 2, "observacao": "Sem cebola"},
                {"produto_id": bebida, "quantidade": 2},
                {"produto_id": doce, "quantidade": 1},
            ]
        },
    )
    assert resposta.status_code == 201
    dados = resposta.json()
    assert Decimal(dados["preco_pedido"]) == Decimal("46.50")
    assert [item["produto_id"] for item in dados["itens"]] == produtos_categorias
    assert [Decimal(item["preco_total"]) for item in dados["itens"]] == [
        Decimal("25.00"),
        Decimal("12.00"),
        Decimal("9.50"),
    ]
    with Session(banco) as sessao:
        pedido = sessao.get(Pedido, pedido_id)
        assert {item.produto_id for item in pedido.itens} == set(produtos_categorias)
        assert len({item.produto.categoria_id for item in pedido.itens}) == 3
        assert pedido.preco == Decimal("46.50")


@pytest.mark.parametrize(
    "situacao, status",
    [("inexistente", 404), ("produto_inativo", 409), ("categoria_inativa", 409)],
)
def test_lote_invalido_preserva_itens_e_total_anteriores(
    cliente,
    headers_cliente,
    rota,
    produtos_categorias,
    pedido_id,
    banco,
    situacao,
    status,
):
    pastel, bebida, doce = produtos_categorias
    anterior = cliente.post(rota, headers=headers_cliente, json={"produto_id": pastel})
    assert anterior.status_code == 201
    if situacao == "inexistente":
        doce = 99999
    else:
        with Session(banco) as sessao:
            produto = sessao.get(Produto, doce)
            if situacao == "produto_inativo":
                produto.ativo = False
            else:
                produto.categoria.ativo = False
            sessao.commit()
    resposta = cliente.post(
        f"{rota}/batch",
        headers=headers_cliente,
        json={"itens": [{"produto_id": bebida}, {"produto_id": doce}]},
    )
    assert resposta.status_code == status
    with Session(banco) as sessao:
        pedido = sessao.get(Pedido, pedido_id)
        assert len(pedido.itens) == 1
        assert pedido.itens[0].produto_id == pastel
        assert pedido.preco == Decimal("12.50")


def test_lote_exige_autenticacao_e_propriedade(
    cliente, headers_admin, rota, produtos_categorias, pedido_id, banco
):
    dados = {
        "itens": [{"produto_id": produto_id} for produto_id in produtos_categorias]
    }
    assert cliente.post(f"{rota}/batch", json=dados).status_code == 401
    assert (
        cliente.post(f"{rota}/batch", headers=headers_admin, json=dados).status_code
        == 404
    )
    verificar_pedido_vazio(banco, pedido_id)


def test_lote_rejeita_dados_invalidos(
    cliente, headers_cliente, rota, produtos_categorias, pedido_id, banco
):
    pastel, bebida, _ = produtos_categorias
    for itens in [
        [],
        [{"produto_id": pastel}] * 101,
        [{"produto_id": pastel}, {"produto_id": bebida, "quantidade": 0}],
        [{"produto_id": pastel, "preco_unitario": "0.01"}],
    ]:
        resposta = cliente.post(
            f"{rota}/batch", headers=headers_cliente, json={"itens": itens}
        )
        assert resposta.status_code == 422
    verificar_pedido_vazio(banco, pedido_id)


def test_adiciona_item_e_atualiza_preco(
    cliente, headers_cliente, rota, produto_id, pedido_id, banco
):
    resposta = cliente.post(
        rota,
        headers=headers_cliente,
        json={"produto_id": produto_id, "quantidade": 3, "observacao": "Sem cebola"},
    )
    assert resposta.status_code == 201
    dados = resposta.json()
    assert Decimal(dados["preco_pedido"]) == Decimal("37.50")
    assert Decimal(dados["item"]["preco_unitario"]) == Decimal("12.50")
    assert Decimal(dados["item"]["preco_total"]) == Decimal("37.50")
    assert dados["item"]["pedido_id"] == pedido_id
    with Session(banco) as sessao:
        pedido = sessao.get(Pedido, pedido_id)
        assert pedido.preco == Decimal("37.50")
        assert len(pedido.itens) == 1
        assert pedido.itens[0].produto_id == produto_id
        assert pedido.itens[0].quantidade == 3
        assert pedido.itens[0].observacao == "Sem cebola"


def test_preserva_preco_anterior_e_soma_itens(
    cliente, headers_cliente, headers_admin, rota, produto_id, pedido_id, banco
):
    dados = {"produto_id": produto_id, "quantidade": 2}
    primeira = cliente.post(rota, headers=headers_cliente, json=dados)
    assert primeira.status_code == 201
    assert (
        cliente.patch(
            f"/products/{produto_id}", headers=headers_admin, json={"preco": "15.00"}
        ).status_code
        == 200
    )
    segunda = cliente.post(
        rota, headers=headers_cliente, json={"produto_id": produto_id}
    )
    assert segunda.status_code == 201
    assert Decimal(segunda.json()["preco_pedido"]) == Decimal("40.00")
    assert (
        cliente.delete(f"/products/{produto_id}", headers=headers_admin).status_code
        == 204
    )
    with Session(banco) as sessao:
        itens = sessao.scalars(select(ItemPedido).order_by(ItemPedido.id)).all()
        assert [item.preco_unitario for item in itens] == [
            Decimal("12.50"),
            Decimal("15.00"),
        ]
        assert [item.quantidade for item in itens] == [2, 1]
        assert sessao.get(Pedido, pedido_id).preco == Decimal("40.00")
        assert sessao.get(Produto, produto_id).ativo is False


def test_bloqueia_inclusao_sem_token(cliente, rota, produto_id, banco, pedido_id):
    assert cliente.post(rota, json={"produto_id": produto_id}).status_code == 401
    verificar_pedido_vazio(banco, pedido_id)


def test_bloqueia_inclusao_em_pedido_de_outro_usuario(
    cliente, headers_admin, rota, produto_id, banco, pedido_id
):
    assert (
        cliente.post(
            rota, headers=headers_admin, json={"produto_id": produto_id}
        ).status_code
        == 404
    )
    verificar_pedido_vazio(banco, pedido_id)


@pytest.mark.parametrize(
    "status", ["CONFIRMADO", "EM_PREPARACAO", "FINALIZADO", "CANCELADO"]
)
def test_bloqueia_pedido_nao_pendente(
    cliente, headers_cliente, rota, produto_id, banco, pedido_id, status
):
    with Session(banco) as sessao:
        sessao.get(Pedido, pedido_id).status = status
        sessao.commit()
    assert (
        cliente.post(
            rota, headers=headers_cliente, json={"produto_id": produto_id}
        ).status_code
        == 409
    )
    verificar_pedido_vazio(banco, pedido_id)


def test_pedido_inexistente(cliente, headers_cliente, produto_id):
    assert (
        cliente.post(
            "/orders/99999/items",
            headers=headers_cliente,
            json={"produto_id": produto_id},
        ).status_code
        == 404
    )


def test_produto_inexistente(cliente, headers_cliente, rota, banco, pedido_id):
    assert (
        cliente.post(
            rota, headers=headers_cliente, json={"produto_id": 99999}
        ).status_code
        == 404
    )
    verificar_pedido_vazio(banco, pedido_id)


@pytest.mark.parametrize("desativar_categoria", [False, True])
def test_bloqueia_produto_indisponivel(
    cliente,
    headers_cliente,
    rota,
    produto_id,
    categoria_id,
    banco,
    pedido_id,
    desativar_categoria,
):
    with Session(banco) as sessao:
        if desativar_categoria:
            sessao.get(Categoria, categoria_id).ativo = False
        else:
            sessao.get(Produto, produto_id).ativo = False
        sessao.commit()
    assert (
        cliente.post(
            rota, headers=headers_cliente, json={"produto_id": produto_id}
        ).status_code
        == 409
    )
    verificar_pedido_vazio(banco, pedido_id)


@pytest.mark.parametrize(
    "dados_invalidos",
    [
        {"quantidade": 0},
        {"quantidade": -1},
        {"quantidade": 1001},
        {"quantidade": 1.5},
        {"quantidade": True},
        {"preco_unitario": "0.01"},
        {"preco_total": "0.01"},
        {"pedido_id": 99999},
        {"usuario_id": 99999},
    ],
)
def test_rejeita_dados_invalidos_ou_manipulacao(
    cliente, headers_cliente, rota, produto_id, banco, pedido_id, dados_invalidos
):
    assert (
        cliente.post(
            rota,
            headers=headers_cliente,
            json={"produto_id": produto_id, **dados_invalidos},
        ).status_code
        == 422
    )
    verificar_pedido_vazio(banco, pedido_id)


@pytest.mark.parametrize(
    "quantidade, preco", [(0, "12.50"), (1001, "12.50"), (1, "-0.01")]
)
def test_restricoes_no_banco(banco, pedido_id, produto_id, quantidade, preco):
    with Session(banco) as sessao:
        sessao.add(
            ItemPedido(
                pedido_id=pedido_id,
                produto_id=produto_id,
                quantidade=quantidade,
                preco_unitario=Decimal(preco),
            )
        )
        with pytest.raises(IntegrityError):
            sessao.commit()
