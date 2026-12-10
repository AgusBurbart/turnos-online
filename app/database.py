from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from app.config import DATABASE_URL

url = DATABASE_URL
# Render da la URL como "postgres://..." o "postgresql://...": usamos el driver psycopg 3.
for prefijo in ("postgres://", "postgresql://"):
    if url.startswith(prefijo):
        url = url.replace(prefijo, "postgresql+psycopg://", 1)

connect_args = {"check_same_thread": False} if url.startswith("sqlite") else {}
engine = create_engine(url, connect_args=connect_args)
SessionLocal = sessionmaker(bind=engine, autoflush=False)


class Base(DeclarativeBase):
    pass


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
