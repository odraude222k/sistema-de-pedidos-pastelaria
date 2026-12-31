from typing import Annotated

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.auth.models import Usuario
from app.auth.router import verificar_token
from app.database import get_db

security = HTTPBearer()

def obter_usuario_autenticado(
    credenciais: Annotated[
        HTTPAuthorizationCredentials, Depends(security)
    ],
    session: Annotated[Session, Depends(get_db)],
) -> Usuario:
    return verificar_token(
        credenciais.credentials,
        session,
        tipo_esperado="access",
    )