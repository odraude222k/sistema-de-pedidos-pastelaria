from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth.dependencies import obter_usuario_admin
from app.categories.models import Categoria
from app.database import get_db
from app.products.models import Produto
from app.products.schemas import (
    ProdutoAtualizarSchema,
    ProdutoCriarSchema,
    ProdutoRespostaSchema,
)

router = APIRouter(prefix="/products", tags=["Produtos"])


def obter_produto(produto_id: int, session: Session) -> Produto:
    produto = session.get(Produto, produto_id)
    if produto is None:
        raise HTTPException(status_code=404, detail="Produto não encontrado")
    return produto


def validar_categoria(categoria_id: int, session: Session) -> None:
    categoria = session.get(Categoria, categoria_id)
    if categoria is None:
        raise HTTPException(status_code=404, detail="Categoria não encontrada")
    if not categoria.ativo:
        raise HTTPException(status_code=409, detail="Categoria indisponível")


@router.post(
    "",
    response_model=ProdutoRespostaSchema,
    status_code=201,
    dependencies=[Depends(obter_usuario_admin)],
)
def criar_produto(
    dados: ProdutoCriarSchema, session: Annotated[Session, Depends(get_db)]
):
    validar_categoria(dados.categoria_id, session)
    produto = Produto(**dados.model_dump())
    session.add(produto)
    session.commit()
    return produto


@router.get("", response_model=list[ProdutoRespostaSchema])
def listar_produtos(
    session: Annotated[Session, Depends(get_db)], categoria_id: int | None = None
):
    consulta = (
        select(Produto)
        .join(Produto.categoria)
        .where(Produto.ativo.is_(True), Categoria.ativo.is_(True))
        .order_by(Produto.id)
    )
    if categoria_id is not None:
        consulta = consulta.where(Produto.categoria_id == categoria_id)
    return session.scalars(consulta).all()


@router.get(
    "/admin",
    response_model=list[ProdutoRespostaSchema],
    dependencies=[Depends(obter_usuario_admin)],
)
def listar_produtos_admin(session: Annotated[Session, Depends(get_db)]):
    return session.scalars(select(Produto).order_by(Produto.id)).all()


@router.get("/{produto_id}", response_model=ProdutoRespostaSchema)
def consultar_produto(produto_id: int, session: Annotated[Session, Depends(get_db)]):
    produto = obter_produto(produto_id, session)
    if not produto.ativo or not produto.categoria.ativo:
        raise HTTPException(status_code=404, detail="Produto não encontrado")
    return produto


@router.patch(
    "/{produto_id}",
    response_model=ProdutoRespostaSchema,
    dependencies=[Depends(obter_usuario_admin)],
)
def atualizar_produto(
    produto_id: int,
    dados: ProdutoAtualizarSchema,
    session: Annotated[Session, Depends(get_db)],
):
    produto = obter_produto(produto_id, session)
    alteracoes = dados.model_dump(exclude_unset=True)
    if "categoria_id" in alteracoes or alteracoes.get("ativo") is True:
        validar_categoria(alteracoes.get("categoria_id", produto.categoria_id), session)
    for campo, valor in alteracoes.items():
        setattr(produto, campo, valor)
    session.commit()
    return produto


@router.delete(
    "/{produto_id}", status_code=204, dependencies=[Depends(obter_usuario_admin)]
)
def desativar_produto(produto_id: int, session: Annotated[Session, Depends(get_db)]):
    produto = obter_produto(produto_id, session)
    produto.ativo = False
    session.commit()
    return Response(status_code=204)
