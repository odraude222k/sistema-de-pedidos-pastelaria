from sqlalchemy.orm import Session

from app.categories.models import Categoria

ROTA = "/categories"


def test_admin_cria_categoria(cliente, headers_admin, banco):
    resposta = cliente.post(ROTA, headers=headers_admin, json={"nome": "Bebidas"})
    assert resposta.status_code == 201
    dados = resposta.json()
    assert dados["nome"] == "Bebidas"
    assert dados["ativo"] is True
    with Session(banco) as sessao:
        assert sessao.get(Categoria, dados["id"]).nome == "Bebidas"


def test_categoria_duplicada(cliente, headers_admin, categoria_id):
    resposta = cliente.post(
        ROTA, headers=headers_admin, json={"nome": "Pastéis salgados"}
    )
    assert resposta.status_code == 409


def test_apenas_admin_cria_categoria(cliente, headers_cliente):
    dados = {"nome": "Bebidas"}
    assert cliente.post(ROTA, json=dados).status_code == 401
    assert cliente.post(ROTA, headers=headers_cliente, json=dados).status_code == 403


def test_rejeita_nome_vazio(cliente, headers_admin):
    assert (
        cliente.post(ROTA, headers=headers_admin, json={"nome": "   "}).status_code
        == 422
    )


def test_lista_apenas_categorias_ativas(cliente, banco, categoria_id):
    with Session(banco) as sessao:
        sessao.add(Categoria(nome="Indisponíveis", ativo=False))
        sessao.commit()
    resposta = cliente.get(ROTA)
    assert resposta.status_code == 200
    assert [categoria["id"] for categoria in resposta.json()] == [categoria_id]
