"use strict";

// Cliente local de la API. Todo el texto de la API se inserta con textContent
// (nunca como HTML) para evitar XSS. El token se guarda solo en sessionStorage
// (se borra al cerrar la pestaña); es una decisión de equilibrio documentada en el informe.

const DEFECTO_API = "http://localhost:8000";
const $ = (id) => document.getElementById(id);

const estado = { api: sessionStorage.getItem("api_url") || DEFECTO_API, token: sessionStorage.getItem("token"), personal: sessionStorage.getItem("personal") === "1" };

function mensaje(texto, esError) {
  const m = $("mensaje");
  m.textContent = texto;
  m.style.color = esError ? "#a00000" : "#0a5c0a";
}

function registrar(metodo, url, codigo, nota) {
  const li = document.createElement("li");
  const hora = new Date().toLocaleTimeString();
  li.textContent = `${hora}  ${metodo} ${url}  ->  ${codigo}${nota ? "  (" + nota + ")" : ""}`;
  li.className = typeof codigo === "number" && codigo < 400 ? "ok" : "error";
  $("registro").prepend(li);
}

// Todas las peticiones pasan por aquí: registran método, URL y estado HTTP.
async function pedir(metodo, ruta, cuerpo, conToken = true) {
  const url = estado.api.replace(/\/+$/, "") + ruta;
  const opciones = { method: metodo, headers: { "Content-Type": "application/json" }, mode: "cors" };
  if (conToken && estado.token) opciones.headers["Authorization"] = "Token " + estado.token;
  if (cuerpo !== undefined) opciones.body = JSON.stringify(cuerpo);
  let respuesta;
  try {
    respuesta = await fetch(url, opciones);
  } catch (error) {
    registrar(metodo, url, "sin respuesta", "bloqueada por el navegador (CORS) o sin conexión: ver la consola");
    throw new Error("Sin respuesta de la API. Si el servidor está en marcha, el navegador la bloqueó por CORS.");
  }
  let datos = null;
  if (respuesta.status !== 204) {
    try { datos = await respuesta.json(); } catch (e) { datos = null; }
  }
  registrar(metodo, url, respuesta.status);
  return { estado: respuesta.status, ok: respuesta.ok, datos };
}

function textoErrores(datos) {
  if (!datos) return "";
  if (datos.detail) return datos.detail;
  return Object.entries(datos).map(([campo, msgs]) => `${campo}: ${[].concat(msgs).join(" ")}`).join(" | ");
}

function pintarSesion() {
  const dentro = Boolean(estado.token);
  $("bloque-productos").hidden = !dentro;
  $("btn-salir").hidden = !dentro;
  $("form-login").hidden = dentro;
  $("sesion").textContent = dentro ? `Sesión iniciada${estado.personal ? " (personal)" : ""}.` : "Sin sesión.";
  document.querySelectorAll(".solo-personal").forEach((e) => (e.hidden = !estado.personal));
}

function celda(fila, texto) {
  const td = document.createElement("td");
  td.textContent = texto;
  fila.appendChild(td);
  return td;
}

async function cargar() {
  try {
    const r = await pedir("GET", "/api/productos/");
    if (r.estado === 401) { cerrarLocal(); mensaje("La sesión no es válida. Inicie sesión de nuevo.", true); return; }
    if (!r.ok) { mensaje(textoErrores(r.datos) || "Error al consultar.", true); return; }
    const tabla = $("tabla");
    tabla.replaceChildren();
    for (const p of r.datos) {
      const fila = document.createElement("tr");
      celda(fila, p.id); celda(fila, p.nombre); celda(fila, p.precio); celda(fila, p.stock);
      const c1 = celda(fila, p.costo_interno ?? ""); c1.className = "solo-personal"; c1.hidden = !estado.personal;
      const c2 = celda(fila, p.propietario ?? ""); c2.className = "solo-personal"; c2.hidden = !estado.personal;
      const acc = document.createElement("td");
      const e = document.createElement("button"); e.type = "button"; e.textContent = "Editar"; e.className = "secundario"; e.onclick = () => editar(p);
      const d = document.createElement("button"); d.type = "button"; d.textContent = "Eliminar"; d.onclick = () => eliminar(p.id);
      acc.append(e, " ", d); fila.appendChild(acc);
      tabla.appendChild(fila);
    }
    mensaje(`${r.datos.length} producto(s) cargado(s).`, false);
  } catch (error) { mensaje(error.message, true); }
}

function editar(p) {
  $("p-id").value = p.id; $("p-nombre").value = p.nombre; $("p-descripcion").value = p.descripcion ?? "";
  $("p-precio").value = p.precio; $("p-stock").value = p.stock; $("p-costo").value = p.costo_interno ?? "";
  $("titulo-form").textContent = `Editar producto ${p.id}`; $("btn-guardar").textContent = "Guardar cambios"; $("btn-cancelar").hidden = false;
}

function limpiarForm() {
  $("form-producto").reset(); $("p-id").value = "";
  $("titulo-form").textContent = "Crear producto"; $("btn-guardar").textContent = "Crear"; $("btn-cancelar").hidden = true;
}

async function eliminar(id) {
  if (!window.confirm(`¿Eliminar el producto ${id}?`)) return;
  try {
    const r = await pedir("DELETE", `/api/productos/${id}/`);
    mensaje(r.ok ? "Producto eliminado." : textoErrores(r.datos) || `Error ${r.estado}.`, !r.ok);
    if (r.ok) cargar();
  } catch (error) { mensaje(error.message, true); }
}

function cerrarLocal() {
  estado.token = null; estado.personal = false;
  sessionStorage.removeItem("token"); sessionStorage.removeItem("personal");
  $("tabla").replaceChildren(); pintarSesion();
}

$("form-api").addEventListener("submit", (ev) => {
  ev.preventDefault();
  estado.api = $("api-url").value.trim().replace(/\/+$/, "");
  sessionStorage.setItem("api_url", estado.api);
  mensaje(`API configurada: ${estado.api}`, false);
});

$("form-login").addEventListener("submit", async (ev) => {
  ev.preventDefault();
  try {
    const r = await pedir("POST", "/api/auth/token/", { username: $("usuario").value, password: $("clave").value }, false);
    $("clave").value = "";
    if (!r.ok) { mensaje(textoErrores(r.datos) || `Error ${r.estado}.`, true); return; }
    estado.token = r.datos.token; estado.personal = Boolean(r.datos.es_personal);
    sessionStorage.setItem("token", estado.token); sessionStorage.setItem("personal", estado.personal ? "1" : "0");
    pintarSesion(); mensaje("Sesión iniciada.", false); cargar();
  } catch (error) { mensaje(error.message, true); }
});

$("btn-salir").addEventListener("click", async () => {
  try { await pedir("POST", "/api/auth/logout/"); } catch (e) { /* se cierra igual en el cliente */ }
  cerrarLocal(); mensaje("Sesión cerrada.", false);
});

$("form-producto").addEventListener("submit", async (ev) => {
  ev.preventDefault();
  const cuerpo = { nombre: $("p-nombre").value, descripcion: $("p-descripcion").value, precio: $("p-precio").value, stock: $("p-stock").value };
  if (estado.personal && $("p-costo").value !== "") cuerpo.costo_interno = $("p-costo").value;
  const id = $("p-id").value;
  try {
    const r = id ? await pedir("PUT", `/api/productos/${id}/`, cuerpo) : await pedir("POST", "/api/productos/", cuerpo);
    if (!r.ok) { mensaje(`Rechazado (${r.estado}): ${textoErrores(r.datos)}`, true); return; }
    mensaje(id ? "Producto actualizado." : "Producto creado.", false); limpiarForm(); cargar();
  } catch (error) { mensaje(error.message, true); }
});

$("btn-cancelar").addEventListener("click", limpiarForm);

$("form-id").addEventListener("submit", async (ev) => {
  ev.preventDefault();
  try {
    const r = await pedir("GET", `/api/productos/${encodeURIComponent($("id-buscar").value)}/`);
    mensaje(r.ok ? `Acceso permitido (200): ${r.datos.nombre}` : `Acceso denegado (${r.estado}): ${textoErrores(r.datos) || "no encontrado"}`, !r.ok);
  } catch (error) { mensaje(error.message, true); }
});

$("origen-cliente").textContent = window.location.origin;
$("api-url").value = estado.api;
pintarSesion();
if (estado.token) cargar();
