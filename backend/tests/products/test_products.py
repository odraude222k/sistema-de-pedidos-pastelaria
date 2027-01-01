from decimal import Decimal

import pytest
from sqlalchemy.orm import Session

from app.categories.models import Categoria
from app.products.models import Produto

ROTA = "/products"


@pytest.fixture
def dados_produto(categoria_id):
    return {"categoria_id": categoria_id, "nome": "Pastel de queijo", "preco": "10.50"}


def test_admin_cria_produto(cliente, headers_admin, dados_produto, banco):
    resposta = cliente.post(ROTA, headers=headers_admin, json=dados_produto)
    assert resposta.status_code == 201
    dados = resposta.json()
    assert dados["nome"] == dados_produto["nome"]
    assert Decimal(dados["preco"]) == Decimal("10.50")
    assert dados["ativo"] is True
    with Session(banco) as sessao:
        assert (
            sessao.get(Produto, dados["id"]).categoria_id
            == dados_produto["categoria_id"]
        )


def test_crud_reservado_admin(cliente, headers_cliente, dados_produto, produto_id):
    rota = f"{ROTA}/{produto_id}"
    for metodo, caminho, corpo in [
        ("POST", ROTA, dados_produto),
        ("PATCH", rota, {"preco": "7.00"}),
        ("DELETE", rota, None),
        ("GET", f"{ROTA}/admin", None),
    ]:
        assert cliente.request(metodo, caminho, json=corpo).status_code == 401
        assert (
            cliente.request(
                metodo, caminho, headers=headers_cliente, json=corpo
            ).status_code
            == 403
        )


def test_lista_e_consulta_produto_publico(cliente, produto_id, categoria_id):
    resposta = cliente.get(ROTA, params={"categoria_id": categoria_id})
    assert resposta.status_code == 200
    assert [produto["id"] for produto in resposta.json()] == [produto_id]
    assert cliente.get(ROTA, params={"categoria_id": 99999}).json() == []
    assert cliente.get(f"{ROTA}/{produto_id}").json()["nome"] == "Pastel de carne"
    assert cliente.get(f"{ROTA}/99999").status_code == 404


def test_edita_produto_parcialmente(cliente, headers_admin, produto_id, banco):
    resposta = cliente.patch(
        f"{ROTA}/{produto_id}", headers=headers_admin, json={"preco": "14.25"}
    )
    assert resposta.status_code == 200
    assert resposta.json()["nome"] == "Pastel de carne"
    with Session(banco) as sessao:
        assert sessao.get(Produto, produto_id).preco == Decimal("14.25")


def test_exclusao_logica_e_reativacao(cliente, headers_admin, produto_id, banco):
    rota = f"{ROTA}/{produto_id}"
    assert cliente.delete(rota, headers=headers_admin).status_code == 204
    assert cliente.get(rota).status_code == 404
    assert cliente.get(ROTA).json() == []
    assert (
        cliente.get(f"{ROTA}/admin", headers=headers_admin).json()[0]["ativo"] is False
    )
    with Session(banco) as sessao:
        assert sessao.get(Produto, produto_id).ativo is False
    assert (
        cliente.patch(rota, headers=headers_admin, json={"ativo": True}).status_code
        == 200
    )
    assert cliente.get(rota).status_code == 200


@pytest.mark.parametrize(
    "alteracao",
    [{"preco": "-0.01"}, {"preco": "1.001"}, {"nome": " "}, {"id": 5}, {"preco": None}],
)
def test_valida_produto(cliente, headers_admin, dados_produto, alteracao):
    assert (
        cliente.post(
            ROTA, headers=headers_admin, json={**dados_produto, **alteracao}
        ).status_code
        == 422
    )


@pytest.mark.parametrize(
    "alteracao",
    [
        {"nome": None},
        {"preco": None},
        {"categoria_id": None},
        {"ativo": None},
        {"preco": "-1"},
    ],
)
def test_rejeita_atualizacao_invalida(cliente, headers_admin, produto_id, alteracao):
    assert (
        cliente.patch(
            f"{ROTA}/{produto_id}", headers=headers_admin, json=alteracao
        ).status_code
        == 422
    )


def test_categoria_inexistente(cliente, headers_admin, dados_produto, produto_id):
    assert (
        cliente.post(
            ROTA, headers=headers_admin, json={**dados_produto, "categoria_id": 99999}
        ).status_code
        == 404
    )
    assert (
        cliente.patch(
            f"{ROTA}/{produto_id}", headers=headers_admin, json={"categoria_id": 99999}
        ).status_code
        == 404
    )


def test_categoria_inativa(
    cliente, headers_admin, dados_produto, produto_id, banco, categoria_id
):
    with Session(banco) as sessao:
        sessao.get(Categoria, categoria_id).ativo = False
        sessao.commit()
    assert (
        cliente.post(ROTA, headers=headers_admin, json=dados_produto).status_code == 409
    )
    assert cliente.get(ROTA).json() == []
    assert cliente.get(f"{ROTA}/{produto_id}").status_code == 404


def test_edicao_e_exclusao_produto_inexistente(cliente, headers_admin):
    assert (
        cliente.patch(
            f"{ROTA}/99999", headers=headers_admin, json={"preco": "1.00"}
        ).status_code
        == 404
    )
    assert cliente.delete(f"{ROTA}/99999", headers=headers_admin).status_code == 404
