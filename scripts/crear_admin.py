"""Crea (o actualiza) el usuario del dueño para entrar al panel.

Uso:  python -m scripts.crear_admin <usuario>
La contraseña se pide por teclado y no queda guardada en ningún lado.
"""

import getpass
import sys

from sqlalchemy import select

from app.auth import hashear_password
from app.database import Base, SessionLocal, engine
from app.models import Usuario


def main() -> None:
    if len(sys.argv) != 2:
        print("Uso: python -m scripts.crear_admin <usuario>")
        sys.exit(1)

    nombre = sys.argv[1]
    password = getpass.getpass("Contraseña: ")
    if len(password) < 8:
        print("La contraseña tiene que tener al menos 8 caracteres.")
        sys.exit(1)

    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        usuario = db.scalars(select(Usuario).where(Usuario.usuario == nombre)).first()
        if usuario is None:
            usuario = Usuario(usuario=nombre)
            db.add(usuario)
        usuario.password_hash = hashear_password(password)
        db.commit()
    print(f"Listo: el usuario '{nombre}' ya puede entrar al panel.")


if __name__ == "__main__":
    main()
