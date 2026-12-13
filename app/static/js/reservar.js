// Página para que el cliente reserve un turno en 4 pasos.

import { aTextoFecha, fechaLarga, hora, nombreDia, pedir, precio, textoHorario } from "./api.js";

const DIAS_A_MOSTRAR = 14;

// Lo que el cliente fue eligiendo
const eleccion = { servicio: null, fecha: null, inicio: null };
let diasLaborales = [];

const $ = (id) => document.getElementById(id);

// ---------- Utilidades de interfaz ----------

function habilitarPaso(id, habilitado) {
  $(id).setAttribute("aria-disabled", String(!habilitado));
}

function crear(tag, atributos = {}, ...hijos) {
  const el = document.createElement(tag);
  Object.assign(el, atributos);
  el.append(...hijos);
  return el;
}

// ---------- Paso 0: datos del negocio ----------

async function cargarNegocio() {
  const info = await pedir("/info");
  document.title = `Reservá tu turno · ${info.nombre}`;
  $("nombre-negocio").textContent = info.nombre;
  $("horario-negocio").textContent = textoHorario(info);
  diasLaborales = info.dias_laborales;
}

// ---------- Paso 1: servicio ----------

async function cargarServicios() {
  const servicios = await pedir("/servicios");
  const lista = $("lista-servicios");
  lista.replaceChildren(crear("legend", { className: "solo-lector", textContent: "Servicio" }));

  if (servicios.length === 0) {
    lista.append(crear("p", { className: "vacio", textContent: "Todavía no hay servicios para reservar." }));
    return;
  }

  for (const servicio of servicios) {
    const radio = crear("input", { type: "radio", name: "servicio", value: servicio.id });
    radio.addEventListener("change", () => elegirServicio(servicio));
    lista.append(
      crear(
        "label",
        { className: "servicio" },
        radio,
        crear("span", { className: "nombre", textContent: servicio.nombre }),
        crear("span", { className: "precio", textContent: precio(servicio.precio) }),
        crear("span", { className: "duracion", textContent: `${servicio.duracion_minutos} minutos` }),
      ),
    );
  }
}

function elegirServicio(servicio) {
  eleccion.servicio = servicio;
  eleccion.inicio = null;
  habilitarPaso("paso-dia", true);
  if (eleccion.fecha) cargarHorarios();
  actualizarResumen();
}

// ---------- Paso 2: día ----------

function dibujarDias() {
  const lista = $("lista-dias");
  const hoy = new Date();

  for (let i = 0; i < DIAS_A_MOSTRAR; i++) {
    const fecha = new Date(hoy.getFullYear(), hoy.getMonth(), hoy.getDate() + i);
    const texto = aTextoFecha(fecha);
    // getDay(): 0 = domingo. La API usa 0 = lunes.
    const diaApi = (fecha.getDay() + 6) % 7;
    const abre = diasLaborales.includes(diaApi);

    const boton = crear(
      "button",
      { type: "button", className: "dia", disabled: !abre },
      crear("span", { className: "semana", textContent: i === 0 ? "hoy" : nombreDia(fecha.getDay()).slice(0, 3) }),
      crear("span", { className: "numero-dia", textContent: fecha.getDate() }),
    );
    boton.setAttribute("aria-pressed", "false");
    boton.setAttribute("aria-label", `${fechaLarga(texto)}${abre ? "" : ", cerrado"}`);
    boton.addEventListener("click", () => elegirDia(texto, boton));
    lista.append(boton);
  }
}

function elegirDia(texto, boton) {
  if (!eleccion.servicio) {
    $("lista-servicios").querySelector("input")?.focus();
    return;
  }
  for (const b of $("lista-dias").children) b.setAttribute("aria-pressed", "false");
  boton.setAttribute("aria-pressed", "true");
  eleccion.fecha = texto;
  eleccion.inicio = null;
  actualizarResumen();
  cargarHorarios();
}

// ---------- Paso 3: horario ----------

async function cargarHorarios() {
  const contenedor = $("lista-horarios");
  habilitarPaso("paso-horario", true);
  contenedor.replaceChildren(crear("p", { className: "ayuda", textContent: "Buscando horarios libres…" }));

  const parametros = new URLSearchParams({ fecha: eleccion.fecha, servicio_id: eleccion.servicio.id });
  let horarios;
  try {
    horarios = await pedir(`/disponibilidad?${parametros}`);
  } catch (error) {
    contenedor.replaceChildren(crear("p", { className: "mensaje error", textContent: error.message }));
    return;
  }

  if (horarios.length === 0) {
    contenedor.replaceChildren(
      crear("p", { className: "vacio", textContent: "No quedan horarios libres este día. Probá con otro." }),
    );
    return;
  }

  const manana = horarios.filter((h) => Number(hora(h).slice(0, 2)) < 13);
  const tarde = horarios.filter((h) => Number(hora(h).slice(0, 2)) >= 13);
  contenedor.replaceChildren();
  if (manana.length) contenedor.append(franja("Mañana", manana));
  if (tarde.length) contenedor.append(franja("Tarde", tarde));
}

function franja(titulo, horarios) {
  const grilla = crear("div", { className: "horarios" });
  for (const inicio of horarios) {
    const boton = crear("button", { type: "button", className: "horario", textContent: hora(inicio) });
    boton.setAttribute("aria-pressed", "false");
    boton.addEventListener("click", () => elegirHorario(inicio, boton));
    grilla.append(boton);
  }
  return crear("div", { className: "franja" }, crear("h3", { textContent: titulo }), grilla);
}

function elegirHorario(inicio, boton) {
  for (const b of $("lista-horarios").querySelectorAll(".horario")) b.setAttribute("aria-pressed", "false");
  boton.setAttribute("aria-pressed", "true");
  eleccion.inicio = inicio;
  habilitarPaso("paso-datos", true);
  actualizarResumen();
  $("nombre").focus({ preventScroll: true });
  $("paso-datos").scrollIntoView({ behavior: "smooth", block: "start" });
}

// ---------- Paso 4: datos y reserva ----------

function actualizarResumen() {
  const listo = eleccion.servicio && eleccion.fecha && eleccion.inicio;
  $("boton-reservar").disabled = !listo;
  habilitarPaso("paso-datos", Boolean(listo));
  $("resumen").hidden = !listo;
  if (listo) {
    $("resumen").textContent =
      `${eleccion.servicio.nombre}, el ${fechaLarga(eleccion.fecha)} a las ${hora(eleccion.inicio)}.`;
  }
}

async function reservar(evento) {
  evento.preventDefault();
  const form = evento.target;
  const error = $("error-reserva");
  error.hidden = true;

  if (!form.checkValidity()) {
    error.textContent = "Completá tu nombre y un teléfono de 8 a 15 números, sin espacios ni guiones.";
    error.hidden = false;
    return;
  }

  const boton = $("boton-reservar");
  boton.disabled = true;
  boton.textContent = "Reservando…";
  try {
    const turno = await pedir("/turnos", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        servicio_id: eleccion.servicio.id,
        inicio: eleccion.inicio,
        cliente_nombre: form.nombre.value.trim(),
        cliente_telefono: form.telefono.value.trim(),
      }),
    });
    mostrarConfirmacion(turno);
  } catch (e) {
    error.textContent =
      e.message === "Ese horario no está disponible"
        ? "Alguien reservó ese horario recién. Elegí otro."
        : e.message;
    error.hidden = false;
    if (eleccion.fecha) cargarHorarios();
    eleccion.inicio = null;
    actualizarResumen();
  } finally {
    boton.textContent = "Reservar turno";
  }
}

function mostrarConfirmacion(turno) {
  $("reserva").hidden = true;
  $("confirmacion-cuando").textContent = `${fechaLarga(turno.inicio.slice(0, 10))}\n${hora(turno.inicio)} h`;
  $("confirmacion-servicio").textContent = `${turno.servicio.nombre}, hasta las ${hora(turno.fin)}.`;
  $("confirmacion-codigo").textContent = turno.codigo;
  const seccion = $("confirmacion");
  seccion.hidden = false;
  seccion.focus();
}

// ---------- Cancelar ----------

async function cancelar(evento) {
  evento.preventDefault();
  const resultado = $("resultado-cancelar");
  const codigo = $("codigo-cancelar").value.trim();
  if (!codigo) return;
  try {
    await pedir(`/turnos/${encodeURIComponent(codigo)}`, { method: "DELETE" });
    resultado.className = "mensaje";
    resultado.textContent = "Turno cancelado. El horario quedó libre para otra persona.";
  } catch (e) {
    resultado.className = "mensaje error";
    resultado.textContent =
      e.message === "Turno no encontrado" ? "No encontramos un turno activo con ese código. Revisalo." : e.message;
  }
  resultado.hidden = false;
}

// ---------- Inicio ----------

async function iniciar() {
  $("form-reserva").addEventListener("submit", reservar);
  $("form-cancelar").addEventListener("submit", cancelar);
  try {
    await cargarNegocio();
    dibujarDias();
    await cargarServicios();
  } catch (e) {
    $("lista-servicios").replaceChildren(
      crear("p", { className: "mensaje error", textContent: `No se pudo cargar la página: ${e.message}` }),
    );
  }
}

iniciar();
