from datetime import datetime

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app import config, models
from app.database import Base, get_db
from app.main import app

# En los tests la "hora actual" es siempre el viernes 1/1/2027 a las 12:00.
AHORA_FIJA = datetime(2027, 1, 1, 12, 0)
LUNES = "2027-01-04"


@pytest.fixture
def sesion():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(bind=engine)
    TestingSession = sessionmaker(bind=engine, autoflush=False)
    with TestingSession() as s:
        yield s


@pytest.fixture
def client(sesion):
    app.dependency_overrides[get_db] = lambda: sesion
    app.dependency_overrides[config.ahora] = lambda: AHORA_FIJA
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


@pytest.fixture
def corte(sesion):
    """Un servicio de 30 minutos."""
    servicio = models.Servicio(nombre="Corte de pelo", duracion_minutos=30, precio=8000)
    sesion.add(servicio)
    sesion.commit()
    return servicio


@pytest.fixture
def color(sesion):
    """Un servicio de 90 minutos."""
    servicio = models.Servicio(nombre="Coloración", duracion_minutos=90, precio=25000)
    sesion.add(servicio)
    sesion.commit()
    return servicio


def reservar(client, servicio_id, inicio, nombre="Juan Pérez", telefono="3755123456"):
    return client.post(
        "/turnos",
        json={
            "servicio_id": servicio_id,
            "inicio": inicio,
            "cliente_nombre": nombre,
            "cliente_telefono": telefono,
        },
    )
