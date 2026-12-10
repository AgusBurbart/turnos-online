from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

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


# La página web (HTML, CSS y JS) se sirve desde la misma API.
# Va al final: primero se resuelven las rutas de la API y lo demás busca un archivo.
CARPETA_WEB = Path(__file__).parent / "static"
app.mount("/", StaticFiles(directory=CARPETA_WEB, html=True), name="web")
