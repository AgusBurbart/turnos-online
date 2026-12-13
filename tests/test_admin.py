from datetime import datetime, timedelta, timezone

import jwt
import pytest

from app import config, models
from app.auth import hashear_password
from tests.conftest import LUNES, reservar


@pytest.fixture
def duenio(sesion):
    sesion.add(models.Usuario(usuario="duenio", password_hash=hashear_password("clave-segura")))
    sesion.commit()


@pytest.fixture
def headers(client, duenio):
    respuesta = client.post("/auth/login", data={"username": "duenio", "password": "clave-segura"})
    return {"Authorization": f"Bearer {respuesta.json()['access_token']}"}


# ---------- Login ----------


def test_login_correcto_devuelve_token(client, duenio):
    respuesta = client.post("/auth/login", data={"username": "duenio", "password": "clave-segura"})
    assert respuesta.status_code == 200
    assert respuesta.json()["token_type"] == "bearer"


def test_login_con_password_incorrecta(client, duenio):
    respuesta = client.post("/auth/login", data={"username": "duenio", "password": "otra"})
    assert respuesta.status_code == 401


def test_la_password_no_se_guarda_en_texto_plano(sesion, duenio):
    usuario = sesion.query(models.Usuario).first()
    assert usuario.password_hash != "clave-segura"


# ---------- Protección del panel ----------


def test_el_panel_exige_token(client):
    assert client.get("/admin/agenda", params={"fecha": LUNES}).status_code == 401


def test_token_falso_es_rechazado(client):
    headers = {"Authorization": "Bearer cualquier-cosa"}
    assert client.get("/admin/agenda", params={"fecha": LUNES}, headers=headers).status_code == 401


def test_token_vencido_es_rechazado(client, duenio):
    vencido = jwt.encode(
        {"sub": "duenio", "exp": datetime.now(timezone.utc) - timedelta(minutes=1)},
        config.SECRET_KEY,
        algorithm=config.ALGORITMO_JWT,
    )
    headers = {"Authorization": f"Bearer {vencido}"}
    assert client.get("/admin/agenda", params={"fecha": LUNES}, headers=headers).status_code == 401


# ---------- Agenda ----------


def test_agenda_ordenada_y_sin_cancelados(client, headers, corte):
    reservar(client, corte.id, f"{LUNES}T11:00:00", nombre="Segundo")
    reservar(client, corte.id, f"{LUNES}T09:00:00", nombre="Primero")
    codigo = reservar(client, corte.id, f"{LUNES}T10:00:00", nombre="Cancelado").json()["codigo"]
    client.delete(f"/turnos/{codigo}")

    agenda = client.get("/admin/agenda", params={"fecha": LUNES}, headers=headers).json()
    assert [t["cliente_nombre"] for t in agenda] == ["Primero", "Segundo"]
    assert agenda[0]["cliente_telefono"] == "3755123456"  # el dueño sí ve el teléfono

    con_cancelados = client.get(
        "/admin/agenda", params={"fecha": LUNES, "incluir_cancelados": True}, headers=headers
    ).json()
    assert len(con_cancelados) == 3


# ---------- Servicios ----------


def test_crear_servicio(client, headers):
    respuesta = client.post(
        "/admin/servicios",
        json={"nombre": "Barba", "duracion_minutos": 20, "precio": 5000},
        headers=headers,
    )
    assert respuesta.status_code == 201
    assert client.get("/servicios").json()[0]["nombre"] == "Barba"


def test_desactivar_servicio_lo_saca_de_la_lista_publica(client, headers, corte):
    client.patch(f"/admin/servicios/{corte.id}", json={"activo": False}, headers=headers)
    assert client.get("/servicios").json() == []
    assert len(client.get("/admin/servicios", headers=headers).json()) == 1


def test_actualizar_servicio_inexistente(client, headers):
    assert client.patch("/admin/servicios/99", json={"precio": 1}, headers=headers).status_code == 404
