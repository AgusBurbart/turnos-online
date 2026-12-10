"""Reglas de negocio de los horarios.

Son funciones "puras": reciben datos y devuelven un resultado, sin tocar la base
ni la hora del sistema. Por eso son muy fáciles de testear.
"""

from datetime import date, datetime, time, timedelta


def se_superponen(inicio_a: datetime, fin_a: datetime, inicio_b: datetime, fin_b: datetime) -> bool:
    """Dos turnos se pisan si uno empieza antes de que termine el otro, y viceversa.

    Un turno que termina 10:00 y otro que empieza 10:00 NO se pisan.
    """
    return inicio_a < fin_b and inicio_b < fin_a


def horarios_libres(
    fecha: date,
    duracion_minutos: int,
    ocupados: list[tuple[datetime, datetime]],
    ahora: datetime,
    hora_apertura: int,
    hora_cierre: int,
    dias_laborales: set[int],
    intervalo_minutos: int,
) -> list[datetime]:
    """Devuelve los horarios de inicio disponibles para un servicio en un día.

    - Solo días laborales.
    - El turno tiene que empezar y terminar dentro del horario del negocio.
    - No puede pisarse con un turno ya ocupado.
    - No se ofrecen horarios que ya pasaron.
    """
    if fecha.weekday() not in dias_laborales:
        return []

    duracion = timedelta(minutes=duracion_minutos)
    paso = timedelta(minutes=intervalo_minutos)
    apertura = datetime.combine(fecha, time(hora_apertura))
    cierre = datetime.combine(fecha, time(hora_cierre))

    libres = []
    inicio = apertura
    while inicio + duracion <= cierre:
        fin = inicio + duracion
        pisado = any(se_superponen(inicio, fin, o_inicio, o_fin) for o_inicio, o_fin in ocupados)
        if inicio > ahora and not pisado:
            libres.append(inicio)
        inicio += paso
    return libres
