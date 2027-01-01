from decimal import Decimal

import pytest
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.products.models import Produto


def test_persiste_produto(banco, categoria_id):
    with Session(banco) as sessao:
        produto = Produto(
            nome="Pastel de carne",
            descricao="Carne moída",
            preco=Decimal("12.50"),
            categoria_id=categoria_id,
        )
        sessao.add(produto)
        sessao.commit()
        produto_id = produto.id

    with Session(banco) as sessao:
        produto = sessao.get(Produto, produto_id)
        assert produto.id > 0
        assert produto.nome == "Pastel de carne"
        assert produto.categoria_id == categoria_id
        assert produto.categoria.nome == "Pastéis salgados"
        assert produto.descricao == "Carne moída"
        assert produto.preco == Decimal("12.50")
        assert isinstance(produto.preco, Decimal)
        assert produto.ativo is True
        assert produto.imagem_url is None
        assert produto.criado_em is not None
        assert produto.atualizado_em is not None


def test_permite_produto_inativo(banco, categoria_id):
    with Session(banco) as sessao:
        produto = Produto(
            nome="Pastel de queijo",
            preco=Decimal("10.00"),
            ativo=False,
            categoria_id=categoria_id,
        )
        sessao.add(produto)
        sessao.commit()
        assert produto.ativo is False


@pytest.mark.parametrize(
    "dados",
    [
        {"nome": "Pastel", "preco": Decimal("-0.01")},
        {"preco": Decimal("12.00")},
        {"nome": "Pastel"},
    ],
)
def test_rejeita_produto_invalido(banco, categoria_id, dados):
    with Session(banco) as sessao:
        sessao.add(Produto(categoria_id=categoria_id, **dados))
        with pytest.raises(IntegrityError):
            sessao.commit()


@pytest.mark.parametrize("categoria_id_invalido", [None, 99999])
def test_rejeita_produto_sem_categoria_valida(banco, categoria_id_invalido):
    with Session(banco) as sessao:
        sessao.add(
            Produto(
                nome="Pastel",
                preco=Decimal("10.00"),
                categoria_id=categoria_id_invalido,
            )
        )
        with pytest.raises(IntegrityError):
            sessao.commit()
