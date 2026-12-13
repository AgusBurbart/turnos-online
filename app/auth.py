"""Login del dueño con contraseña hasheada y token JWT.

Flujo:
1. El dueño manda usuario y contraseña a POST /auth/login.
2. Si son correctos, recibe un token JWT firmado con SECRET_KEY.
3. En cada pedido al panel manda el token en el header: Authorization: Bearer <token>.
4. `usuario_actual` verifica la firma y la fecha de vencimiento del token.
"""

from datetime import datetime, timedelta, timezone
from typing import Annotated

import bcrypt
import jwt
from fastapi import Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import config, models
from app.database import get_db

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")


def hashear_password(password: str) -> str:
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()


def verificar_password(password: str, password_hash: str) -> bool:
    return bcrypt.checkpw(password.encode(), password_hash.encode())


def crear_token(usuario: str) -> str:
    vence = datetime.now(timezone.utc) + timedelta(minutes=config.MINUTOS_VALIDEZ_TOKEN)
    return jwt.encode({"sub": usuario, "exp": vence}, config.SECRET_KEY, algorithm=config.ALGORITMO_JWT)


def autenticar(db: Session, usuario: str, password: str) -> models.Usuario | None:
    encontrado = db.scalars(select(models.Usuario).where(models.Usuario.usuario == usuario)).first()
    if encontrado is None or not verificar_password(password, encontrado.password_hash):
        return None
    return encontrado


def usuario_actual(
    token: Annotated[str, Depends(oauth2_scheme)],
    db: Annotated[Session, Depends(get_db)],
) -> models.Usuario:
    """Dependencia que protege los endpoints del panel."""
    error = HTTPException(
        status_code=401,
        detail="Token inválido o vencido",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        datos = jwt.decode(token, config.SECRET_KEY, algorithms=[config.ALGORITMO_JWT])
    except jwt.PyJWTError:
        raise error from None

    usuario = db.scalars(select(models.Usuario).where(models.Usuario.usuario == datos.get("sub"))).first()
    if usuario is None:
        raise error
    return usuario
