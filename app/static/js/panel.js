// Panel del dueño: login, agenda del día y servicios.

import { aTextoFecha, desdeTextoFecha, fechaLarga, hora, pedir, precio } from "./api.js";

const $ = (id) => document.getElementById(id);

// ---------- Token ----------
// Se guarda en sessionStorage: se borra al cerrar la pestaña.
// Si el navegador no deja usarlo (modo privado estricto), queda solo en memoria.

let token = null;

function guardarToken(valor) {
  token = valor;
  try {
    if (valor) sessionStorage.setItem("token", valor);
    else sessionStorage.removeItem("token");
  } catch {
    /* sin almacenamiento: seguimos con la variable */
  }
}

function leerToken() {
  try {
    return sessionStorage.getItem("token");
  } catch {
    return null;
  }
}

/** Pedido al panel con el token. Si vence, vuelve al login. */
async function pedirAdmin(ruta, opciones = {}) {
  try {
    return await pedir(ruta, {
      ...opciones,
      headers: { ...opciones.headers, Authorization: `Bearer ${token}` },
    });
  } catch (e) {
    if (e.message === "Token inválido o vencido") {
      salir("Tu sesión venció. Volvé a entrar.");
    }
    throw e;
  }
}

function crear(tag, atributos = {}, ...hijos) {
  const el = document.createElement(tag);
  Object.assign(el, atributos);
  el.append(...hijos);
  return el;
}

// ---------- Login ----------

async function entrar(evento) {
  evento.preventDefault();
  const error = $("error-login");
  error.hidden = true;
  try {
    // El login usa el formato de formulario de OAuth2, no JSON.
    const datos = await pedir("/auth/login", { method: "POST", body: new URLSearchParams(new FormData(evento.target)) });
    guardarToken(datos.access_token);
    mostrarPanel();
  } catch (e) {
    error.textContent = e.message;
    error.hidden = false;
  }
}

function salir(mensaje) {
  guardarToken(null);
  $("panel").hidden = true;
  $("seccion-login").hidden = false;
  if (typeof mensaje === "string") {
    $("error-login").textContent = mensaje;
    $("error-login").hidden = false;
  }
}

async function mostrarPanel() {
  $("seccion-login").hidden = true;
  $("panel").hidden = false;
  $("fecha-agenda").value = aTextoFecha(new Date());
  await Promise.all([cargarAgenda(), cargarServicios()]);
}

// ---------- Agenda ----------

async function cargarAgenda() {
  const fecha = $("fecha-agenda").value;
  if (!fecha) return;
  $("titulo-dia").textContent = fechaLarga(fecha);
  const lista = $("agenda");

  let turnos;
  try {
    turnos = await pedirAdmin(`/admin/agenda?fecha=${fecha}&incluir_cancelados=true`);
  } catch (e) {
    lista.replaceChildren(crear("li", { className: "mensaje error", textContent: e.message }));
    return;
  }

  if (turnos.length === 0) {
    lista.replaceChildren(crear("li", { className: "vacio", textContent: "No hay turnos este día." }));
    return;
  }

  lista.replaceChildren(
    ...turnos.map((t) => {
      const whatsapp = crear("a", {
        href: `https://wa.me/549${t.cliente_telefono}`,
        target: "_blank",
        rel: "noopener",
        textContent: `WhatsApp ${t.cliente_telefono}`,
      });
      return crear(
        "li",
        { className: t.cancelado ? "cancelado" : "" },
        crear("span", { className: "hora" }, hora(t.inicio), crear("small", { textContent: `a ${hora(t.fin)}` })),
        crear("span", { className: "cliente", textContent: t.cliente_nombre + (t.cancelado ? " (canceló)" : "") }),
        crear("span", { className: "detalle", textContent: t.servicio.nombre }),
        crear("span", { className: "detalle" }, whatsapp),
      );
    }),
  );
}

function moverDia(dias) {
  const fecha = desdeTextoFecha($("fecha-agenda").value || aTextoFecha(new Date()));
  fecha.setDate(fecha.getDate() + dias);
  $("fecha-agenda").value = aTextoFecha(fecha);
  cargarAgenda();
}

// ---------- Servicios ----------

async function cargarServicios() {
  const servicios = await pedirAdmin("/admin/servicios");
  $("tabla-servicios").replaceChildren(
    ...servicios.map((s) => {
      const casilla = crear("input", { type: "checkbox", checked: s.activo });
      casilla.setAttribute("aria-label", `${s.nombre} se puede reservar`);
      casilla.addEventListener("change", () => cambiarActivo(s.id, casilla));
      return crear(
        "tr",
        {},
        crear("td", { textContent: s.nombre }),
        crear("td", { className: "numero", textContent: `${s.duracion_minutos} min` }),
        crear("td", { className: "numero", textContent: precio(s.precio) }),
        crear("td", {}, casilla),
      );
    }),
  );
}

async function cambiarActivo(id, casilla) {
  casilla.disabled = true;
  try {
    await pedirAdmin(`/admin/servicios/${id}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ activo: casilla.checked }),
    });
  } catch {
    casilla.checked = !casilla.checked; // vuelve atrás si falló
  } finally {
    casilla.disabled = false;
  }
}

async function agregarServicio(evento) {
  evento.preventDefault();
  const error = $("error-servicio");
  error.hidden = true;
  try {
    await pedirAdmin("/admin/servicios", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        nombre: $("servicio-nombre").value.trim(),
        duracion_minutos: Number($("servicio-duracion").value),
        precio: Number($("servicio-precio").value),
      }),
    });
    evento.target.reset();
    await cargarServicios();
  } catch (e) {
    error.textContent = e.message;
    error.hidden = false;
  }
}

// ---------- Inicio ----------

async function iniciar() {
  $("form-login").addEventListener("submit", entrar);
  $("salir").addEventListener("click", () => salir());
  $("fecha-agenda").addEventListener("change", cargarAgenda);
  $("dia-anterior").addEventListener("click", () => moverDia(-1));
  $("dia-siguiente").addEventListener("click", () => moverDia(1));
  $("form-servicio").addEventListener("submit", agregarServicio);

  pedir("/info")
    .then((info) => {
      $("nombre-negocio").textContent = info.nombre;
      document.title = `Panel · ${info.nombre}`;
    })
    .catch(() => {});

  const guardado = leerToken();
  if (guardado) {
    token = guardado;
    try {
      await mostrarPanel();
    } catch {
      /* si el token venció, pedirAdmin ya volvió al login */
    }
  }
}

iniciar();
