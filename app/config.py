"""Configuración del negocio y de la aplicación.

Los valores se pueden cambiar con variables de entorno sin tocar el código.
"""

import os
from datetime import datetime
from zoneinfo import ZoneInfo

# --- Base de datos ---
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./turnos.db")

# --- Datos del negocio ---
NOMBRE_NEGOCIO = os.getenv("NOMBRE_NEGOCIO", "Peluquería Centro")

# --- Horario del negocio ---
HORA_APERTURA = int(os.getenv("HORA_APERTURA", "9"))  # 9:00
HORA_CIERRE = int(os.getenv("HORA_CIERRE", "18"))  # 18:00
# Días que atiende: 0 = lunes ... 6 = domingo. Por defecto, de lunes a sábado.
DIAS_LABORALES = {int(d) for d in os.getenv("DIAS_LABORALES", "0,1,2,3,4,5").split(",")}
# Cada cuántos minutos puede empezar un turno (9:00, 9:30, 10:00...).
INTERVALO_MINUTOS = int(os.getenv("INTERVALO_MINUTOS", "30"))
ZONA_HORARIA = ZoneInfo(os.getenv("ZONA_HORARIA", "America/Argentina/Buenos_Aires"))

# --- Login del dueño (JWT) ---
# En producción SECRET_KEY TIENE que venir de una variable de entorno.
SECRET_KEY = os.getenv("SECRET_KEY", "clave-solo-para-desarrollo-cambiar-en-produccion")
ALGORITMO_JWT = "HS256"
MINUTOS_VALIDEZ_TOKEN = int(os.getenv("MINUTOS_VALIDEZ_TOKEN", "480"))  # 8 horas


def ahora() -> datetime:
    """Fecha y hora actual en la zona del negocio, sin zona horaria adjunta.

    Guardamos todo en hora local del negocio porque es la que ven el dueño
    y los clientes. Se usa como dependencia para poder "congelar" la hora en los tests.
    """
    return datetime.now(ZONA_HORARIA).replace(tzinfo=None, microsecond=0)
