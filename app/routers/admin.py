"""Endpoints del dueño: login, agenda del día y manejo de servicios."""

from datetime import date, datetime, time, timedelta
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import models, schemas
from app.auth import autenticar, crear_token, usuario_actual
from app.database import get_db

Db = Annotated[Session, Depends(get_db)]

router_auth = APIRouter(prefix="/auth", tags=["login"])

# Todos los endpoints de este router exigen estar logueado.
router = APIRouter(prefix="/admin", tags=["panel del dueño"], dependencies=[Depends(usuario_actual)])


@router_auth.post("/login", response_model=schemas.Token)
def login(form: Annotated[OAuth2PasswordRequestForm, Depends()], db: Db):
    usuario = autenticar(db, form.username, form.password)
    if usuario is None:
        raise HTTPException(status_code=401, detail="Usuario o contraseña incorrectos")
    return schemas.Token(access_token=crear_token(usuario.usuario))


@router.get("/agenda", response_model=list[schemas.TurnoAgenda])
def agenda_del_dia(fecha: date, db: Db, incluir_cancelados: bool = False):
    desde = datetime.combine(fecha, time.min)
    consulta = select(models.Turno).where(
        models.Turno.inicio >= desde,
        models.Turno.inicio < desde + timedelta(days=1),
    )
    if not incluir_cancelados:
        consulta = consulta.where(models.Turno.cancelado.is_(False))
    return db.scalars(consulta.order_by(models.Turno.inicio)).all()


@router.get("/servicios", response_model=list[schemas.Servicio])
def todos_los_servicios(db: Db):
    """Incluye los desactivados, a diferencia de GET /servicios."""
    return db.scalars(select(models.Servicio).order_by(models.Servicio.id)).all()


@router.post("/servicios", response_model=schemas.Servicio, status_code=201)
def crear_servicio(datos: schemas.ServicioCrear, db: Db):
    servicio = models.Servicio(**datos.model_dump())
    db.add(servicio)
    db.commit()
    db.refresh(servicio)
    return servicio


@router.patch("/servicios/{id}", response_model=schemas.Servicio)
def actualizar_servicio(id: int, datos: schemas.ServicioActualizar, db: Db):
    servicio = db.get(models.Servicio, id)
    if servicio is None:
        raise HTTPException(status_code=404, detail="Servicio no encontrado")
    for campo, valor in datos.model_dump(exclude_unset=True, exclude_none=True).items():
        setattr(servicio, campo, valor)
    db.commit()
    db.refresh(servicio)
    return servicio
