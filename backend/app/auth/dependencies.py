from typing import Annotated

from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.auth.models import Usuario
from app.auth.router import verificar_token
from app.database import get_db

security = HTTPBearer()


def obter_usuario_autenticado(
    credenciais: Annotated[HTTPAuthorizationCredentials, Depends(security)],
    session: Annotated[Session, Depends(get_db)],
) -> Usuario:
    return verificar_token(
        credenciais.credentials,
        session,
        tipo_esperado="access",
    )


def obter_usuario_admin(
    usuario: Annotated[Usuario, Depends(obter_usuario_autenticado)],
) -> Usuario:
    if not usuario.admin:
        raise HTTPException(status_code=403, detail="Acesso restrito a administradores")
    return usuario
