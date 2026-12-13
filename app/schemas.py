from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

# ---------- Negocio ----------


class InfoNegocio(BaseModel):
    nombre: str
    hora_apertura: int
    hora_cierre: int
    dias_laborales: list[int]


# ---------- Servicios ----------


class ServicioCrear(BaseModel):
    nombre: str = Field(min_length=3, max_length=80)
    duracion_minutos: int = Field(ge=10, le=480)
    precio: int = Field(ge=0)


class ServicioActualizar(BaseModel):
    nombre: str | None = Field(default=None, min_length=3, max_length=80)
    duracion_minutos: int | None = Field(default=None, ge=10, le=480)
    precio: int | None = Field(default=None, ge=0)
    activo: bool | None = None


class Servicio(ServicioCrear):
    model_config = ConfigDict(from_attributes=True)

    id: int
    activo: bool


# ---------- Turnos ----------


class TurnoCrear(BaseModel):
    servicio_id: int
    inicio: datetime
    cliente_nombre: str = Field(min_length=3, max_length=80)
    # Solo números, entre 8 y 15 dígitos (ej: 3755123456)
    cliente_telefono: str = Field(pattern=r"^\d{8,15}$")


class TurnoReservado(BaseModel):
    """Lo que ve el cliente al reservar. Incluye el código para cancelar."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    servicio: Servicio
    inicio: datetime
    fin: datetime
    cliente_nombre: str
    codigo: str


class TurnoAgenda(BaseModel):
    """Lo que ve el dueño en su agenda."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    servicio: Servicio
    inicio: datetime
    fin: datetime
    cliente_nombre: str
    cliente_telefono: str
    cancelado: bool


# ---------- Login ----------


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
