from datetime import UTC, datetime, timedelta
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from jose import JWTError, jwt
from sqlalchemy.orm import Session

from app.auth.models import Usuario
from app.auth.schemas import LoginSchema, RefreshTokenSchema, UsuarioSchema
from app.config import settings
from app.core.security import gerar_hash_senha, verificar_senha
from app.database import get_db

router = APIRouter(prefix="/auth", tags=["Autenticação"])


def criar_token(id_usuario, duracao_token: timedelta, tipo_token):

    data_expiracao = datetime.now(UTC) + duracao_token

    payload = {
        "sub": str(id_usuario),
        "exp": data_expiracao,
        "tipo": tipo_token,
    }

    return jwt.encode(payload, settings.secret_key, settings.algorithm)


def verificar_token(token, session: Session, tipo_esperado):
    erro = HTTPException(
        status_code=401,
        detail="Token inválido ou expirado",
        headers={"WWW-Authenticate": "Bearer"},
    )

    try:
        payload = jwt.decode(
            token,
            settings.secret_key,
            algorithms=[settings.algorithm],
            options={
                "require_exp": True,
                "require_sub": True,
            },
        )

        if payload.get("tipo") != tipo_esperado:
            raise erro

        id_usuario = int(payload["sub"])

    except (JWTError, ValueError, TypeError):
        raise erro from None

    usuario = session.get(Usuario, id_usuario)

    if not usuario or not usuario.ativo:
        raise erro

    return usuario


def autenticar_usuario(email, senha, session):
    usuario = session.query(Usuario).filter(Usuario.email == email).first()

    if not usuario or not usuario.ativo or not verificar_senha(senha, usuario.senha):
        return False

    return usuario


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
    usuario = autenticar_usuario(login_schema.email, login_schema.senha, session)
    if not usuario:
        raise HTTPException(
            status_code=401,
            detail="E-mail não cadastrado ou credenciais inválidas",
        )
    else:
        access_token = criar_token(
            usuario.id,
            duracao_token=timedelta(minutes=settings.access_token_expire_minutes),
            tipo_token="access",
        )
        refresh_token = criar_token(
            usuario.id, duracao_token=timedelta(days=7), tipo_token="refresh"
        )
        return {
            "access_token": access_token,
            "token_type": "Bearer",
            "refresh_token": refresh_token,
        }


@router.post("/refresh")
def use_refresh_token(
    refresh_schema: RefreshTokenSchema, session: Annotated[Session, Depends(get_db)]
):

    usuario = verificar_token(
        refresh_schema.refresh_token,
        session,
        tipo_esperado="refresh",
    )

    access_token = criar_token(
        usuario.id,
        duracao_token=timedelta(minutes=settings.access_token_expire_minutes),
        tipo_token="access",
    )

    return {
        "access_token": access_token,
        "token_type": "Bearer",
    }
