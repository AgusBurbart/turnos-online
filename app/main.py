from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.database import Base, engine
from app.routers import admin, publico


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(
    title="Turnos online",
    description="Reservas de turnos para negocios locales, sin superposiciones.",
    version="1.0.0",
    lifespan=lifespan,
)

app.include_router(publico.router)
app.include_router(admin.router_auth)
app.include_router(admin.router)


@app.get("/salud", tags=["sistema"])
def salud():
    """Lo usa Render para saber si la API está viva."""
    return {"estado": "ok"}
