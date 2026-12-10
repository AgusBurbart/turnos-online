from tests.conftest import LUNES, reservar


def test_salud(client):
    assert client.get("/salud").json() == {"estado": "ok"}


def test_lista_solo_servicios_activos(client, sesion, corte, color):
    color.activo = False
    sesion.commit()
    nombres = [s["nombre"] for s in client.get("/servicios").json()]
    assert nombres == ["Corte de pelo"]


def test_disponibilidad_de_un_dia_libre(client, corte):
    horarios = client.get("/disponibilidad", params={"fecha": LUNES, "servicio_id": corte.id}).json()
    assert horarios[0] == f"{LUNES}T09:00:00"
    assert horarios[-1] == f"{LUNES}T17:30:00"  # 17:30 + 30 min = cierre
    assert len(horarios) == 18


def test_disponibilidad_de_servicio_inexistente(client):
    assert client.get("/disponibilidad", params={"fecha": LUNES, "servicio_id": 99}).status_code == 404


def test_reservar_turno(client, corte):
    respuesta = reservar(client, corte.id, f"{LUNES}T10:00:00")
    assert respuesta.status_code == 201
    datos = respuesta.json()
    assert datos["fin"] == f"{LUNES}T10:30:00"
    assert datos["servicio"]["nombre"] == "Corte de pelo"
    assert len(datos["codigo"]) == 6
    assert datos["codigo"].isalnum() and datos["codigo"].isupper()


def test_el_horario_reservado_deja_de_estar_libre(client, corte):
    reservar(client, corte.id, f"{LUNES}T10:00:00")
    horarios = client.get("/disponibilidad", params={"fecha": LUNES, "servicio_id": corte.id}).json()
    assert f"{LUNES}T10:00:00" not in horarios


def test_no_se_puede_reservar_un_turno_que_se_pisa(client, corte, color):
    # Coloración de 10:00 a 11:30 ocupa el corte de las 11:00
    assert reservar(client, color.id, f"{LUNES}T10:00:00").status_code == 201
    respuesta = reservar(client, corte.id, f"{LUNES}T11:00:00", nombre="Ana Gómez")
    assert respuesta.status_code == 409


def test_no_se_puede_reservar_fuera_de_horario(client, corte):
    assert reservar(client, corte.id, f"{LUNES}T20:00:00").status_code == 409
    assert reservar(client, corte.id, f"{LUNES}T10:15:00").status_code == 409  # no es múltiplo de 30
    assert reservar(client, corte.id, "2027-01-03T10:00:00").status_code == 409  # domingo


def test_no_se_puede_reservar_en_el_pasado(client, corte):
    assert reservar(client, corte.id, "2027-01-01T10:00:00").status_code == 409


def test_telefono_invalido(client, corte):
    assert reservar(client, corte.id, f"{LUNES}T10:00:00", telefono="abc").status_code == 422


def test_cancelar_libera_el_horario(client, corte):
    codigo = reservar(client, corte.id, f"{LUNES}T10:00:00").json()["codigo"]
    # Acepta el código escrito en minúsculas
    assert client.delete(f"/turnos/{codigo.lower()}").status_code == 204

    horarios = client.get("/disponibilidad", params={"fecha": LUNES, "servicio_id": corte.id}).json()
    assert f"{LUNES}T10:00:00" in horarios


def test_cancelar_con_codigo_invalido(client):
    assert client.delete("/turnos/no-existe").status_code == 404
