"""Tablas de la base de datos.

Relación principal: un Servicio tiene muchos Turnos (uno a muchos).
Cada Turno guarda a qué servicio pertenece con `servicio_id` (clave foránea).
"""

from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Servicio(Base):
    __tablename__ = "servicios"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    nombre: Mapped[str] = mapped_column(String(80))
    duracion_minutos: Mapped[int] = mapped_column(Integer)
    precio: Mapped[int] = mapped_column(Integer)  # en pesos, sin centavos
    # En vez de borrar un servicio lo desactivamos: así no se pierden los turnos viejos.
    activo: Mapped[bool] = mapped_column(Boolean, default=True)

    turnos: Mapped[list["Turno"]] = relationship(back_populates="servicio")


class Turno(Base):
    __tablename__ = "turnos"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    servicio_id: Mapped[int] = mapped_column(ForeignKey("servicios.id"))
    cliente_nombre: Mapped[str] = mapped_column(String(80))
    cliente_telefono: Mapped[str] = mapped_column(String(20))
    inicio: Mapped[datetime] = mapped_column(DateTime, index=True)
    fin: Mapped[datetime] = mapped_column(DateTime)
    cancelado: Mapped[bool] = mapped_column(Boolean, default=False)
    # Código que recibe el cliente para poder cancelar su turno sin tener cuenta.
    codigo: Mapped[str] = mapped_column(String(20), unique=True, index=True)

    servicio: Mapped[Servicio] = relationship(back_populates="turnos")


class Usuario(Base):
    """Usuarios que pueden entrar al panel (el dueño del negocio)."""

    __tablename__ = "usuarios"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    usuario: Mapped[str] = mapped_column(String(50), unique=True)
    # Nunca guardamos la contraseña: guardamos su hash (bcrypt).
    password_hash: Mapped[str] = mapped_column(String(100))
