"""Endpoints para los clientes: ver servicios, horarios libres, reservar y cancelar."""

import secrets
from datetime import date, datetime, time, timedelta
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import config, models, schemas
from app.database import get_db
from app.disponibilidad import horarios_libres

router = APIRouter(tags=["clientes"])

# Letras y números fáciles de dictar por teléfono: sin 0/O ni 1/I/L.
ALFABETO_CODIGO = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"


def nuevo_codigo() -> str:
    return "".join(secrets.choice(ALFABETO_CODIGO) for _ in range(6))


Db = Annotated[Session, Depends(get_db)]
Ahora = Annotated[datetime, Depends(config.ahora)]


def servicio_activo_o_404(db: Session, servicio_id: int) -> models.Servicio:
    servicio = db.get(models.Servicio, servicio_id)
    if servicio is None or not servicio.activo:
        raise HTTPException(status_code=404, detail="Servicio no encontrado")
    return servicio


def turnos_ocupados(db: Session, fecha: date) -> list[tuple[datetime, datetime]]:
    """Inicio y fin de los turnos no cancelados de ese día."""
    desde = datetime.combine(fecha, time.min)
    hasta = desde + timedelta(days=1)
    consulta = select(models.Turno.inicio, models.Turno.fin).where(
        models.Turno.inicio >= desde,
        models.Turno.inicio < hasta,
        models.Turno.cancelado.is_(False),
    )
    return [(inicio, fin) for inicio, fin in db.execute(consulta)]


def libres_para(db: Session, servicio: models.Servicio, fecha: date, ahora: datetime) -> list[datetime]:
    return horarios_libres(
        fecha=fecha,
        duracion_minutos=servicio.duracion_minutos,
        ocupados=turnos_ocupados(db, fecha),
        ahora=ahora,
        hora_apertura=config.HORA_APERTURA,
        hora_cierre=config.HORA_CIERRE,
        dias_laborales=config.DIAS_LABORALES,
        intervalo_minutos=config.INTERVALO_MINUTOS,
    )


@router.get("/info", response_model=schemas.InfoNegocio)
def info_del_negocio():
    """Nombre y horario, para mostrar en la página."""
    return schemas.InfoNegocio(
        nombre=config.NOMBRE_NEGOCIO,
        hora_apertura=config.HORA_APERTURA,
        hora_cierre=config.HORA_CIERRE,
        dias_laborales=sorted(config.DIAS_LABORALES),
    )


@router.get("/servicios", response_model=list[schemas.Servicio])
def listar_servicios(db: Db):
    consulta = select(models.Servicio).where(models.Servicio.activo.is_(True)).order_by(models.Servicio.id)
    return db.scalars(consulta).all()


@router.get("/disponibilidad", response_model=list[datetime])
def ver_disponibilidad(fecha: date, servicio_id: int, db: Db, ahora: Ahora):
    servicio = servicio_activo_o_404(db, servicio_id)
    return libres_para(db, servicio, fecha, ahora)


@router.post("/turnos", response_model=schemas.TurnoReservado, status_code=201)
def reservar_turno(datos: schemas.TurnoCrear, db: Db, ahora: Ahora):
    servicio = servicio_activo_o_404(db, datos.servicio_id)
    inicio = datos.inicio.replace(tzinfo=None, second=0, microsecond=0)

    # La regla es simple: solo se puede reservar un horario que figure como libre.
    # Eso ya cubre horario del negocio, días laborales, pasado y superposición.
    if inicio not in libres_para(db, servicio, inicio.date(), ahora):
        raise HTTPException(status_code=409, detail="Ese horario no está disponible")

    turno = models.Turno(
        servicio_id=servicio.id,
        cliente_nombre=datos.cliente_nombre,
        cliente_telefono=datos.cliente_telefono,
        inicio=inicio,
        fin=inicio + timedelta(minutes=servicio.duracion_minutos),
        codigo=nuevo_codigo(),
    )
    db.add(turno)
    db.commit()
    db.refresh(turno)
    return turno


@router.delete("/turnos/{codigo}", status_code=204)
def cancelar_turno(codigo: str, db: Db, ahora: Ahora):
    codigo = codigo.strip().upper()
    turno = db.scalars(select(models.Turno).where(models.Turno.codigo == codigo)).first()
    if turno is None or turno.cancelado:
        raise HTTPException(status_code=404, detail="Turno no encontrado")
    if turno.inicio <= ahora:
        raise HTTPException(status_code=400, detail="No se puede cancelar un turno que ya pasó")
    turno.cancelado = True
    db.commit()
