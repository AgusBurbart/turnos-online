"""Se ejecuta al arrancar el contenedor (ver Dockerfile).

1. Carga los servicios de ejemplo si la base está vacía.
2. Si están las variables ADMIN_USUARIO y ADMIN_PASSWORD, crea o actualiza
   el usuario del dueño. Así se puede configurar en Render sin usar una consola.
"""

import os

from sqlalchemy import select

from app.auth import hashear_password
from app.database import Base, SessionLocal, engine
from app.models import Usuario
from scripts import datos_ejemplo


def main() -> None:
    Base.metadata.create_all(bind=engine)
    datos_ejemplo.main()

    usuario = os.getenv("ADMIN_USUARIO")
    password = os.getenv("ADMIN_PASSWORD")
    if not usuario or not password:
        print("ADMIN_USUARIO / ADMIN_PASSWORD no configurados: no creo usuario.")
        return

    with SessionLocal() as db:
        existente = db.scalars(select(Usuario).where(Usuario.usuario == usuario)).first()
        if existente is None:
            existente = Usuario(usuario=usuario)
            db.add(existente)
        existente.password_hash = hashear_password(password)
        db.commit()
    print(f"Usuario '{usuario}' listo.")


if __name__ == "__main__":
    main()
