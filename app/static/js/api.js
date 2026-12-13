// Funciones compartidas para hablar con la API y mostrar fechas.

/**
 * Hace un pedido a la API y devuelve el JSON.
 * Si la API responde con error, lanza un Error con el mensaje que mandó el servidor.
 */
export async function pedir(ruta, opciones = {}) {
  const respuesta = await fetch(ruta, opciones);
  if (respuesta.status === 204) return null;

  const datos = await respuesta.json().catch(() => null);
  if (!respuesta.ok) {
    throw new Error(mensajeDeError(respuesta.status, datos));
  }
  return datos;
}

function mensajeDeError(status, datos) {
  const detalle = datos?.detail;
  // FastAPI devuelve los errores de validación (422) como una lista.
  if (Array.isArray(detalle)) {
    return "Revisá los datos: hay campos con un formato incorrecto.";
  }
  if (typeof detalle === "string") return detalle;
  return `Error ${status}. Probá de nuevo en un momento.`;
}

// ---------- Fechas ----------
// La API devuelve fechas como "2027-01-04T10:30:00" en hora del negocio.
// Las tratamos como texto para que el navegador no las corra de zona horaria.

const DIAS = ["domingo", "lunes", "martes", "miércoles", "jueves", "viernes", "sábado"];
const MESES = [
  "enero", "febrero", "marzo", "abril", "mayo", "junio",
  "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre",
];

/** "2027-01-04T10:30:00" -> "10:30" */
export function hora(iso) {
  return iso.slice(11, 16);
}

/** Date local -> "2027-01-04" */
export function aTextoFecha(fecha) {
  const a = fecha.getFullYear();
  const m = String(fecha.getMonth() + 1).padStart(2, "0");
  const d = String(fecha.getDate()).padStart(2, "0");
  return `${a}-${m}-${d}`;
}

/** "2027-01-04" -> Date local (a las 00:00) */
export function desdeTextoFecha(texto) {
  const [a, m, d] = texto.split("-").map(Number);
  return new Date(a, m - 1, d);
}

/** "2027-01-04" -> "lunes 4 de enero" */
export function fechaLarga(texto) {
  const fecha = desdeTextoFecha(texto);
  return `${DIAS[fecha.getDay()]} ${fecha.getDate()} de ${MESES[fecha.getMonth()]}`;
}

export function nombreDia(numero) {
  return DIAS[numero];
}

export function precio(pesos) {
  return pesos.toLocaleString("es-AR", { style: "currency", currency: "ARS", maximumFractionDigits: 0 });
}

/** Texto para el horario: [0,1,2,3,4,5] + 9 + 18 -> "lunes a sábado, de 9 a 18 h" */
export function textoHorario(info) {
  // Python cuenta los días desde el lunes (0); JavaScript desde el domingo (0).
  const nombres = info.dias_laborales.map((d) => DIAS[(d + 1) % 7]);
  const dias = nombres.length > 2 ? `${nombres[0]} a ${nombres.at(-1)}` : nombres.join(" y ");
  return `Atendemos de ${dias}, de ${info.hora_apertura} a ${info.hora_cierre} h.`;
}
