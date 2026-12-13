"""Carga servicios de ejemplo (una peluquería) si la base está vacía.

Uso:  python -m scripts.datos_ejemplo
"""

from sqlalchemy import func, select

from app.database import Base, SessionLocal, engine
from app.models import Servicio

SERVICIOS = [
    ("Corte de pelo", 30, 8000),
    ("Corte y barba", 45, 11000),
    ("Coloración", 90, 25000),
]


def main() -> None:
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        if db.scalar(select(func.count()).select_from(Servicio)):
            print("Ya hay servicios cargados, no hago nada.")
            return
        for nombre, duracion, precio in SERVICIOS:
            db.add(Servicio(nombre=nombre, duracion_minutos=duracion, precio=precio))
        db.commit()
    print(f"Cargados {len(SERVICIOS)} servicios de ejemplo.")


if __name__ == "__main__":
    main()
