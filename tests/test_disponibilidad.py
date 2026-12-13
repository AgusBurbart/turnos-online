from datetime import date, datetime

from app.disponibilidad import horarios_libres, se_superponen

LUNES = date(2027, 1, 4)
DOMINGO = date(2027, 1, 3)
ANTES = datetime(2027, 1, 1, 8, 0)  # una "hora actual" anterior a todo


def libres(fecha=LUNES, duracion=30, ocupados=(), ahora=ANTES):
    return horarios_libres(
        fecha=fecha,
        duracion_minutos=duracion,
        ocupados=list(ocupados),
        ahora=ahora,
        hora_apertura=9,
        hora_cierre=12,
        dias_laborales={0, 1, 2, 3, 4, 5},
        intervalo_minutos=30,
    )


def h(hora, minuto=0, fecha=LUNES):
    return datetime(fecha.year, fecha.month, fecha.day, hora, minuto)


# ---------- se_superponen ----------


def test_turnos_que_se_pisan():
    assert se_superponen(h(9), h(10), h(9, 30), h(10, 30))


def test_turno_dentro_de_otro():
    assert se_superponen(h(9), h(11), h(9, 30), h(10))


def test_turnos_pegados_no_se_pisan():
    assert not se_superponen(h(9), h(10), h(10), h(11))


# ---------- horarios_libres ----------


def test_dia_completo_libre():
    assert libres() == [h(9), h(9, 30), h(10), h(10, 30), h(11), h(11, 30)]


def test_el_turno_tiene_que_terminar_antes_del_cierre():
    # 60 minutos: el último inicio posible es 11:00 (termina 12:00)
    assert libres(duracion=60)[-1] == h(11)


def test_domingo_no_hay_turnos():
    assert libres(fecha=DOMINGO) == []


def test_saca_los_horarios_ocupados():
    resultado = libres(duracion=60, ocupados=[(h(10), h(10, 30))])
    # 9:30 (hasta 10:30) y 10:00 se pisan con el turno de 10:00 a 10:30
    assert h(9, 30) not in resultado
    assert h(10) not in resultado
    assert h(9) in resultado  # 9:00 a 10:00 termina justo cuando empieza el ocupado
    assert h(10, 30) in resultado


def test_no_ofrece_horarios_que_ya_pasaron():
    assert libres(ahora=h(10, 15)) == [h(10, 30), h(11), h(11, 30)]
