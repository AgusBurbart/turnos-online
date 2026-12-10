def test_info_del_negocio(client):
    info = client.get("/info").json()
    assert info["nombre"]
    assert info["hora_apertura"] < info["hora_cierre"]
    assert info["dias_laborales"] == [0, 1, 2, 3, 4, 5]


def test_la_raiz_sirve_la_pagina_de_reservas(client):
    respuesta = client.get("/")
    assert respuesta.status_code == 200
    assert "Elegí el servicio" in respuesta.text


def test_sirve_el_panel_y_los_archivos(client):
    assert client.get("/panel.html").status_code == 200
    assert client.get("/js/reservar.js").status_code == 200
    assert client.get("/css/estilos.css").status_code == 200


def test_las_rutas_de_la_api_siguen_funcionando(client):
    assert client.get("/salud").json() == {"estado": "ok"}
    assert client.get("/docs").status_code == 200
