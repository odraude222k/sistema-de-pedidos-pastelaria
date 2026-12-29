from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.auth.models import Usuario
from app.auth.schemas import LoginSchema, UsuarioSchema
from app.core.security import gerar_hash_senha
from app.database import get_db

router = APIRouter(prefix="/auth", tags=["Autenticação"])


def criar_token(id_usuario):
    token = f"asdasoudj12312dasd123w1d{id_usuario}"
    return token


@router.post("/criar_conta", status_code=201)
def criar_conta(
    usuario_schema: UsuarioSchema,
    session: Annotated[Session, Depends(get_db)],
):
    usuario = (
        session.query(Usuario).filter(Usuario.email == usuario_schema.email).first()
    )

    if usuario:
        raise HTTPException(
            status_code=409,
            detail="E-mail já cadastrado",
        )

    senha_hash = gerar_hash_senha(usuario_schema.senha)

    novo_usuario = Usuario(
        nome=usuario_schema.nome,
        email=usuario_schema.email,
        senha=senha_hash,
    )

    session.add(novo_usuario)
    session.commit()

    return {"mensagem": "Usuário cadastrado com sucesso"}


@router.post("/login")
async def login(
    login_schema: LoginSchema, session: Annotated[Session, Depends(get_db)]
):
    usuario = session.query(Usuario).filter(Usuario.email == login_schema.email).first()
    if not usuario:
        raise HTTPException(
            status_code=400,
            detail="E-mail não cadastrado",
        )
    else:
        access_token = criar_token(usuario.id)
        return {"access_token": access_token, "token_type": "Bearer"}
