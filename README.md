# Turnos online

[![CI](https://github.com/AgusBurbart/turnos-online/actions/workflows/ci.yml/badge.svg)](https://github.com/AgusBurbart/turnos-online/actions/workflows/ci.yml)

Sistema de turnos para negocios locales (peluquerías, lubricentros, consultorios). El cliente ve los horarios libres y reserva sin llamar ni escribir por WhatsApp. El dueño ve la agenda del día desde un panel con login.

La regla central es que **dos turnos nunca se pisan**. Cada servicio tiene su duración, así que una coloración de 90 minutos bloquea todos los horarios que la superponen.

Hecho con **Python, FastAPI, SQLAlchemy y PostgreSQL** en el backend y **HTML, CSS y JavaScript** sin frameworks en el frontend. Tiene login por **JWT**, tests con pytest y CI en GitHub Actions.

| Reservar | Confirmación | Panel del dueño |
|---|---|---|
| ![Página para reservar: servicio, día, horario y datos](docs/reservar.png) | ![Turno reservado con código para cancelar](docs/confirmacion.png) | ![Panel con la agenda del día y los servicios](docs/panel.png) |

## Instalación

Requisitos: Python 3.10 o más nuevo.

```bash
git clone https://github.com/AgusBurbart/turnos-online.git
cd turnos-online
python -m venv .venv
.venv\Scripts\activate        # Windows
source .venv/bin/activate     # Linux / Mac
pip install -r requirements.txt
```

## Uso

Cargar servicios de ejemplo (una peluquería) y crear el usuario del dueño:

```bash
python -m scripts.datos_ejemplo
python -m scripts.crear_admin duenio     # pide la contraseña por teclado
```

Levantar la API:

```bash
uvicorn app.main:app --reload
```

- `http://localhost:8000` es la página para reservar.
- `http://localhost:8000/panel.html` es el panel del dueño.
- `http://localhost:8000/docs` es la documentación interactiva de la API. Para probar los endpoints del panel, tocá **Authorize** y entrá con el usuario del dueño.

Ejemplo: ver los horarios libres de un lunes para el servicio 1 y reservar uno.

```bash
curl "http://localhost:8000/disponibilidad?fecha=2027-01-04&servicio_id=1"
# ["2027-01-04T09:00:00", "2027-01-04T09:30:00", ...]

curl -X POST http://localhost:8000/turnos -H "Content-Type: application/json" \
  -d '{"servicio_id": 1, "inicio": "2027-01-04T10:00:00", "cliente_nombre": "Juan Pérez", "cliente_telefono": "3755123456"}'
# {"id": 1, "inicio": "2027-01-04T10:00:00", "fin": "2027-01-04T10:30:00", "codigo": "chEoWx3o", ...}
```

El `codigo` sirve para cancelar el turno sin tener cuenta: `DELETE /turnos/{codigo}`.

### Endpoints

| Método | Ruta | Quién | Qué hace |
|---|---|---|---|
| `GET` | `/info` | Cliente | Nombre y horario del negocio |
| `GET` | `/servicios` | Cliente | Servicios activos, con duración y precio |
| `GET` | `/disponibilidad?fecha=&servicio_id=` | Cliente | Horarios libres de ese día para ese servicio |
| `POST` | `/turnos` | Cliente | Reserva un turno (409 si el horario no está libre) |
| `DELETE` | `/turnos/{codigo}` | Cliente | Cancela un turno |
| `POST` | `/auth/login` | Dueño | Devuelve un token JWT |
| `GET` | `/admin/agenda?fecha=` | Dueño | Turnos del día, ordenados, con teléfono del cliente |
| `GET` | `/admin/servicios` | Dueño | Todos los servicios, incluidos los desactivados |
| `POST` | `/admin/servicios` | Dueño | Crea un servicio |
| `PATCH` | `/admin/servicios/{id}` | Dueño | Edita o desactiva un servicio |

## Configuración

| Variable | Obligatoria | Default | Descripción |
|---|---|---|---|
| `NOMBRE_NEGOCIO` | no | `Peluquería Centro` | Nombre que aparece en la página |
| `DATABASE_URL` | no | `sqlite:///./turnos.db` | Conexión a la base (PostgreSQL en producción) |
| `SECRET_KEY` | **sí, en producción** | clave de desarrollo | Clave con la que se firman los tokens JWT |
| `HORA_APERTURA` | no | `9` | Hora a la que abre el negocio |
| `HORA_CIERRE` | no | `18` | Hora a la que cierra |
| `DIAS_LABORALES` | no | `0,1,2,3,4,5` | Días que atiende (0 = lunes, 6 = domingo) |
| `INTERVALO_MINUTOS` | no | `30` | Cada cuántos minutos puede empezar un turno |
| `ZONA_HORARIA` | no | `America/Argentina/Buenos_Aires` | Zona horaria del negocio |
| `MINUTOS_VALIDEZ_TOKEN` | no | `480` | Cuánto dura la sesión del dueño |
| `ADMIN_USUARIO`, `ADMIN_PASSWORD` | no | — | Si están, al arrancar con Docker se crea el usuario del dueño |

## Tests

```bash
pip install -r requirements-dev.txt
pytest
```

Hay 34 tests: la lógica de horarios, los endpoints de clientes, el panel (login, token falso, token vencido) y que la página web se sirva bien. Usan una base en memoria y una "hora actual" fija, así dan siempre el mismo resultado.

## Deploy

`render.yaml` publica la API y una base PostgreSQL en [Render](https://render.com): **New > Blueprint** y elegir este repo. Render genera `SECRET_KEY` solo y pide `ADMIN_PASSWORD` al crear el servicio.

## Estructura

```
app/
  main.py              arma la aplicación y suma los routers
  config.py            horario del negocio y configuración
  models.py            tablas: servicios, turnos, usuarios
  schemas.py           qué datos entran y salen de la API
  disponibilidad.py    reglas de horarios (funciones puras)
  auth.py              contraseñas con bcrypt y tokens JWT
  routers/publico.py   endpoints de clientes
  routers/admin.py     login y panel del dueño
  static/              la página web: index.html (reservar), panel.html, css/ y js/
scripts/               datos de ejemplo, crear usuario, preparar la base
tests/
```

## Decisiones

- **Las reglas de horarios están separadas de la base.** `disponibilidad.py` recibe datos y devuelve horarios, sin tocar la base ni el reloj. Así se testea cada caso (turnos pegados, el último horario del día, domingos) en milisegundos.
- **Solo se puede reservar un horario que figure como libre.** En lugar de validar cada condición por separado, el endpoint calcula los horarios libres y chequea que el pedido esté ahí. Una sola regla cubre horario del negocio, días laborales, pasado y superposición.
- **El cliente cancela con un código, sin crear cuenta.** Pedir registro para sacar un turno espanta clientes.
- **Las contraseñas se guardan con bcrypt**, nunca en texto plano, y el panel usa tokens JWT con vencimiento.
- **Los servicios se desactivan, no se borran**, para no perder el historial de turnos.
- **La página web la sirve la misma API.** Se publica un solo servicio y no hace falta configurar CORS.
- **JavaScript sin frameworks.** Para dos pantallas alcanza con `fetch` y módulos; se lee y se mantiene sin instalar nada.
- **Las fechas se tratan como texto en el navegador.** La API devuelve la hora del negocio (`2027-01-04T10:30:00`); si se convirtiera con `new Date()`, un navegador en otra zona horaria mostraría otra hora.
- **El código para cancelar tiene 6 letras y números sin 0, O, 1 ni I**, para que se pueda dictar por teléfono sin confusiones.

Pendiente: si dos personas reservan el mismo horario en el mismo instante, las dos podrían pasar el chequeo. Para un negocio chico es poco probable. Se resuelve con una restricción en la base o un bloqueo de fila en PostgreSQL.
