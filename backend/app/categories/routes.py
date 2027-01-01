from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.auth.dependencies import obter_usuario_admin
from app.categories.models import Categoria
from app.categories.schemas import CategoriaCriarSchema, CategoriaRespostaSchema
from app.database import get_db

router = APIRouter(prefix="/categories", tags=["Categorias"])


@router.post(
    "",
    response_model=CategoriaRespostaSchema,
    status_code=201,
    dependencies=[Depends(obter_usuario_admin)],
)
def criar_categoria(
    dados: CategoriaCriarSchema, session: Annotated[Session, Depends(get_db)]
):
    categoria = Categoria(**dados.model_dump())
    session.add(categoria)
    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        raise HTTPException(status_code=409, detail="Categoria já cadastrada") from None
    return categoria


@router.get("", response_model=list[CategoriaRespostaSchema])
def listar_categorias(session: Annotated[Session, Depends(get_db)]):
    consulta = select(Categoria).where(Categoria.ativo.is_(True)).order_by(Categoria.id)
    return session.scalars(consulta).all()
