"use strict";

let datos = null;       // mismo formato que modelo.calculo_a_dict
let resultado = null;   // última respuesta de /api/calcular
let temporizador = null, version = 0;
const ESPERA_CALCULO = 300; // ms después del último cambio
const CLAVE_LOCAL = "tormenta.datos.v2";  // v2: ya no arranca con los datos de ejemplo
const METODOS = { California: "California", Temez: "Témez", Snyder: "Snyder", Kirpich: "Kirpich" };

const $ = (s) => document.querySelector(s);
const num = (v) => (v === "" || v === null || v === undefined || isNaN(Number(v)) ? null : Number(v));
const fmt = (v, d = 2) => (v === null || v === undefined || v === "" ? "" : Number(v).toFixed(d));
const SVG = "http://www.w3.org/2000/svg";
function el(tag, attrs = {}, ...hijos) {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) {
    if (k === "class") e.className = v;
    else if (k.startsWith("on")) e.addEventListener(k.slice(2), v);
    else if (v !== null && v !== undefined && v !== false) e.setAttribute(k, v === true ? "" : v);
  }
  for (const h of hijos) e.append(h instanceof Node ? h : document.createTextNode(h ?? ""));
  return e;
}
function svg(tag, attrs = {}, texto) {
  const e = document.createElementNS(SVG, tag);
  for (const [k, v] of Object.entries(attrs)) e.setAttribute(k, v);
  if (texto !== undefined) e.textContent = texto;
  return e;
}
function leerLocal(k) { try { return localStorage.getItem(k); } catch (_) { return null; } }
function escribirLocal(k, v) { try { localStorage.setItem(k, v); } catch (_) { /* sin almacenamiento */ } }
async function api(url, opciones = {}) {
  const r = await fetch(url, opciones);
  if (!r.ok) {
    let t = await r.text();
    try { t = JSON.parse(t).error; } catch (_) { /* texto plano */ }
    throw new Error(t || r.statusText);
  }
  return r;
}
const postJSON = (url, cuerpo) => api(url, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(cuerpo) });
async function descargar(url, cuerpo) {
  const r = await postJSON(url, cuerpo);
  const nombre = (r.headers.get("Content-Disposition") || "").match(/filename\*?=(?:UTF-8'')?"?([^";]+)/i);
  const blob = await r.blob();
  const a = el("a", { href: URL.createObjectURL(blob), download: nombre ? decodeURIComponent(nombre[1]) : "tormenta.xlsx" });
  document.body.append(a); a.click(); a.remove();
}
function estado(texto, clase = "") {
  const e = $("#estado");
  e.textContent = texto;
  e.className = "estado " + clase;
}

// ---------------------------------------------------------------- datos -> formulario
const CAMPOS_CUENCA = ["area_ha", "lc_m", "cota_superior", "cota_descarga"];

function cargarFormulario() {
  $("#nombre").value = datos.cuenca.nombre ?? "";
  for (const k of CAMPOS_CUENCA) $("#" + k).value = datos.cuenca[k] ?? "";
  $("#duracion_h").value = datos.duracion_h ?? "";
  $("#intervalo_min").value = datos.intervalo_min ?? "";
  dibujarLluvia();
  dibujarCasillas();
}

function dibujarLluvia() {
  const cuerpo = $("#tabla-lluvia");
  cuerpo.replaceChildren();
  datos.lluvia.forEach((p, i) => {
    const celda = (k) => el("td", {}, el("input", {
      type: "number", step: "any", class: "dato", value: p[k] ?? "", "aria-label": k,
      oninput: (ev) => {
        const anterior = p.recurrencia;
        p[k] = num(ev.target.value);
        if (k === "recurrencia") {
          datos.recurrencias = datos.recurrencias.map((r) => (r === anterior ? p.recurrencia : r)).filter((r) => r !== null);
          dibujarCasillas();
        }
        cambio();
      },
    }));
    cuerpo.append(el("tr", {}, celda("recurrencia"), celda("a"), celda("b"), celda("c"),
      el("td", {}, el("button", {
        title: "Quitar esta recurrencia",
        onclick: () => {
          datos.lluvia.splice(i, 1);
          datos.recurrencias = datos.recurrencias.filter((r) => r !== p.recurrencia);
          dibujarLluvia(); dibujarCasillas(); cambio();
        },
      }, "Quitar"))));
  });
}

function dibujarCasillas() {
  const cont = $("#casillas-r");
  cont.replaceChildren();
  const valores = [...new Set(datos.lluvia.map((p) => p.recurrencia).filter((r) => r !== null))].sort((a, b) => a - b);
  for (const r of valores) {
    const marcada = datos.recurrencias.includes(r);
    cont.append(el("label", {}, el("input", {
      type: "checkbox", checked: marcada,
      onchange: (ev) => {
        datos.recurrencias = ev.target.checked ? [...datos.recurrencias, r].sort((a, b) => a - b)
          : datos.recurrencias.filter((x) => x !== r);
        cambio();
      },
    }), `${r} años`));
  }
}

// ---------------------------------------------------------------- cálculo automático
function cambio() {
  escribirLocal(CLAVE_LOCAL, JSON.stringify(datos));
  version++;
  clearTimeout(temporizador);
  temporizador = setTimeout(calcular, ESPERA_CALCULO);
}

function limpiarResultados(texto) {
  resultado = null;
  for (const k of ["#v-area", "#v-lc", "#v-h", "#v-s"]) $(k).textContent = "";
  $("#tabla-tc").replaceChildren(el("tr", {}, el("td", { class: "nota" }, texto)));
  $("#duracion_h").placeholder = "";
  $("#avisos").hidden = true;
  $("#resumen-duracion").textContent = "";
  $("#tormentas").replaceChildren(el("div", { class: "vacio" }, texto));
}

async function calcular() {
  const v = version;
  if (CAMPOS_CUENCA.some((k) => datos.cuenca[k] === null || datos.cuenca[k] === undefined)) {
    limpiarResultados("Completá los datos de la cuenca en la pestaña 1.");
    estado("Faltan datos de la cuenca");
    return;
  }
  estado("Calculando…", "trabajando");
  try {
    const r = await (await postJSON("/api/calcular", datos)).json();
    if (v !== version) return;  // llegó un cambio mientras calculaba
    resultado = r;
    mostrar();
    estado("Calculado", "ok");
  } catch (e) {
    if (v !== version) return;
    estado(e.message, "error");
  }
}

// ---------------------------------------------------------------- resultados
function mostrar() {
  const r = resultado;
  const c = r.cuenca;
  $("#v-area").textContent = `${fmt(c.area_km2, 2)} km²`;
  $("#v-lc").textContent = `${fmt(c.lc_km, 3)} km`;
  $("#v-h").textContent = `${fmt(c.desnivel, 2)} m`;
  $("#v-s").textContent = `${fmt(c.pendiente, 6)} m/m`;

  const tabla = $("#tabla-tc");
  tabla.replaceChildren(
    ...r.tc.metodos.map(({ nombre, valor }) => el("tr", {}, el("td", {}, METODOS[nombre] || nombre), el("td", { class: "num" }, fmt(valor)))),
    el("tr", { class: "total" }, el("td", {}, "Promedio"), el("td", { class: "num destacado" }, fmt(r.tc.promedio))),
    el("tr", {}, el("td", {}, "Sugerido (hora entera)"), el("td", { class: "num" }, fmt(r.tc.sugerido, 0))),
  );
  $("#duracion_h").placeholder = fmt(r.tc.sugerido, 0);

  const avisos = $("#avisos");
  avisos.textContent = r.avisos.join("\n");
  avisos.hidden = !r.avisos.length;

  $("#resumen-duracion").textContent = `Duración ${fmt(r.duracion_h, 2).replace(/\.?0+$/, "")} h = ${fmt(r.duracion_h * 60, 0)} min`
    + (r.tormentas.length ? ` · ${r.tormentas[0].duracion.length} bloques` : "");

  const cont = $("#tormentas");
  cont.replaceChildren();
  if (!r.tormentas.length) {
    cont.append(el("div", { class: "vacio" }, datos.recurrencias.length ? "Indicá el intervalo Δt." : "Elegí al menos una recurrencia."));
    return;
  }
  const colores = coloresRojos(r.tormentas.length);
  cont.append(tarjetaGrafico(r, colores));
  cont.append(el("div", { class: "tablas-r" }, ...r.tormentas.map((t, k) => tarjetaTabla(t, colores[k]))));
}

// Tonos de rojo de claro (R menor) a oscuro (R mayor), como el gráfico de la planilla (mismo cálculo que io/excel.py)
function coloresRojos(n) {
  const claro = [0xe6, 0xa5, 0xa3], oscuro = [0x7b, 0x1e, 0x1c];
  if (n === 1) return ["#c0504d"];
  return Array.from({ length: n }, (_, k) =>
    "#" + claro.map((a, j) => Math.round(a + ((oscuro[j] - a) * k) / (n - 1)).toString(16).padStart(2, "0")).join(""));
}

function textoListaR(tormentas) {
  const rs = tormentas.map((t) => t.recurrencia);
  return rs.length === 1 ? `${rs[0]}` : `${rs.slice(0, -1).join(", ")} y ${rs[rs.length - 1]}`;
}

function tarjetaGrafico(r, colores) {
  const duracion = +(r.duracion_h).toFixed(4);
  return el("div", { class: "tarjeta" },
    el("div", { class: "tarjeta-cab" },
      el("h3", {}, `Precipitación de ${duracion} horas de duración (R = ${textoListaR(r.tormentas)} años)`)),
    el("div", { class: "leyenda" }, ...r.tormentas.map((t, k) => el("span", { class: "item" },
      el("span", { class: "muestra", style: `--c:${colores[k]}` }), `R = ${t.recurrencia} años`))),
    grafico(r.tormentas, colores));
}

function tarjetaTabla(t, color) {
  const cuerpo = el("tbody");
  t.duracion.forEach((d, i) => cuerpo.append(el("tr", {},
    el("td", { class: "num" }, fmt(d, d % 1 ? 1 : 0)),
    el("td", { class: "num" }, fmt(t.intensidad[i])),
    el("td", { class: "num" }, fmt(t.acumulada[i])),
    el("td", { class: "num" }, fmt(t.parcial[i])),
    el("td", { class: "num destacado" }, fmt(t.bloques[i])),
  )));
  const total = t.acumulada[t.acumulada.length - 1];
  return el("div", { class: "tarjeta" },
    el("div", { class: "tarjeta-cab" },
      el("h3", {}, el("span", { class: "muestra", style: `--c:${color}` }), ` R = ${t.recurrencia} años`),
      el("span", { class: "nota" }, `A = ${t.a} · B = ${t.b} · C = ${t.c} · Total ${fmt(total)} mm`)),
    el("div", { class: "tabla-cont" }, el("table", { class: "tabla" },
      el("thead", {}, el("tr", {}, el("th", {}, "Dur. (min)"), el("th", {}, "Inten. (mm/h)"), el("th", {}, "Acum. (mm)"),
        el("th", {}, "Parcial (mm)"), el("th", {}, "Bloques alternados (mm)"))),
      cuerpo)));
}

function escalaBonita(maximo) {
  const paso0 = maximo / 5;
  const pot = 10 ** Math.floor(Math.log10(paso0));
  const paso = [1, 2, 2.5, 5, 10].map((m) => m * pot).find((p) => p >= paso0);
  return { paso, tope: Math.ceil(maximo / paso) * paso };
}

// Barras agrupadas: en cada intervalo, una barra por recurrencia (como el gráfico de la planilla)
function grafico(tormentas, colores) {
  const W = 960, H = 380, m = { i: 52, d: 12, s: 16, inf: 44 };
  const ancho = W - m.i - m.d, alto = H - m.s - m.inf;
  const t0 = tormentas[0];
  const fin = t0.duracion[t0.duracion.length - 1];
  const { paso, tope } = escalaBonita(Math.max(...tormentas.flatMap((t) => t.bloques)));
  const x = (v) => m.i + (v / fin) * ancho;
  const y = (v) => m.s + alto - (v / tope) * alto;
  const g = svg("svg", { viewBox: `0 0 ${W} ${H}`, class: "grafico", role: "img",
    "aria-label": `Hietogramas de bloques alternados, R = ${textoListaR(tormentas)} años` });
  for (let v = 0; v <= tope + 1e-9; v += paso) {
    g.append(svg("line", { x1: m.i, x2: W - m.d, y1: y(v), y2: y(v), class: v === 0 ? "eje base" : "eje" }));
    g.append(svg("text", { x: m.i - 6, y: y(v) + 4, "text-anchor": "end", class: "tick" }, +v.toFixed(6)));
  }
  // rótulo de cada intervalo en su final, como la planilla; si hay muchos, uno de cada k
  const cada = Math.ceil(t0.duracion.length / 24);
  t0.duracion.forEach((d, i) => {
    if ((i + 1) % cada && i !== t0.duracion.length - 1) return;
    const desde = i ? t0.duracion[i - 1] : 0;
    g.append(svg("text", { x: (x(desde) + x(d)) / 2, y: H - m.inf + 16, "text-anchor": "middle", class: "tick" }, +d.toFixed(2)));
  });
  g.append(svg("text", { x: m.i + ancho / 2, y: H - 6, "text-anchor": "middle", class: "titulo-eje" }, "Duración (min)"));
  g.append(svg("text", { x: 14, y: m.s + alto / 2, "text-anchor": "middle", class: "titulo-eje",
    transform: `rotate(-90 14 ${m.s + alto / 2})` }, "Precipitación (mm)"));

  const marco = el("div", { class: "marco" }, g);
  const tip = el("div", { class: "tooltip", hidden: true });
  marco.append(tip);
  const n = tormentas.length;
  t0.duracion.forEach((hasta, i) => {
    const desde = i ? t0.duracion[i - 1] : 0;
    const x0 = x(desde), x1 = x(hasta);
    const hueco = (x1 - x0) * 0.15;  // separación entre grupos
    const anchoBarra = (x1 - x0 - 2 * hueco) / n;
    const grupo = svg("g", { class: "grupo" });
    tormentas.forEach((t, k) => {
      const b = t.bloques[i];
      grupo.append(svg("rect", { x: x0 + hueco + k * anchoBarra, width: Math.max(anchoBarra, 0.5), y: y(b),
        height: y(0) - y(b), fill: colores[k] }));
    });
    const zona = svg("rect", { x: x0, width: x1 - x0, y: m.s, height: alto, class: "zona" });
    zona.addEventListener("mouseenter", () => {
      grupo.classList.add("activo");
      tip.replaceChildren(el("div", { class: "tt-x" }, `${+desde.toFixed(2)}–${+hasta.toFixed(2)} min`),
        ...tormentas.map((t, k) => el("div", { class: "tt-fila" }, el("span", { class: "muestra", style: `--c:${colores[k]}` }),
          `R = ${t.recurrencia}: `, el("b", {}, `${fmt(t.bloques[i])} mm`))));
      tip.hidden = false;
      const caja = marco.getBoundingClientRect(), rz = zona.getBoundingClientRect();
      tip.style.left = `${Math.min(rz.right - caja.left + 8, caja.width - 170)}px`;
      tip.style.top = "8px";
    });
    zona.addEventListener("mouseleave", () => { grupo.classList.remove("activo"); tip.hidden = true; });
    g.append(grupo, zona);
  });
  return marco;
}

// ---------------------------------------------------------------- eventos
for (const b of document.querySelectorAll(".pestanas button")) {
  b.addEventListener("click", () => {
    document.querySelectorAll(".pestanas button").forEach((x) => x.classList.toggle("activa", x === b));
    document.querySelectorAll(".tab").forEach((x) => x.classList.toggle("activa", x.id === "tab-" + b.dataset.tab));
    escribirLocal("tormenta.pestana", b.dataset.tab);
  });
}
$("#nombre").addEventListener("input", (e) => { datos.cuenca.nombre = e.target.value; cambio(); });
for (const k of CAMPOS_CUENCA) $("#" + k).addEventListener("input", (e) => { datos.cuenca[k] = num(e.target.value); cambio(); });
$("#duracion_h").addEventListener("input", (e) => { datos.duracion_h = num(e.target.value); cambio(); });
$("#intervalo_min").addEventListener("input", (e) => { datos.intervalo_min = num(e.target.value); cambio(); });
$("#btn-sugerido").addEventListener("click", () => {
  if (!resultado) return;
  datos.duracion_h = resultado.tc.sugerido;
  $("#duracion_h").value = datos.duracion_h;
  cambio();
});
$("#btn-agregar-r").addEventListener("click", () => {
  datos.lluvia.push({ recurrencia: null, a: null, b: null, c: null });
  dibujarLluvia();
  $("#tabla-lluvia tr:last-child input").focus();
});
$("#btn-excel").addEventListener("click", async () => {
  try { await descargar("/api/excel", datos); } catch (e) { estado(e.message, "error"); }
});
$("#btn-nuevo").addEventListener("click", async () => {
  datos = await (await api("/api/inicial")).json();
  cargarFormulario();
  cambio();
});
$("#btn-ejemplo").addEventListener("click", async () => {
  datos = await (await api("/api/ejemplo")).json();
  cargarFormulario();
  cambio();
});

(async function iniciar() {
  try { datos = JSON.parse(leerLocal(CLAVE_LOCAL) || "null"); } catch (_) { datos = null; }
  if (!datos || !datos.cuenca || !Array.isArray(datos.lluvia)) datos = await (await api("/api/inicial")).json();
  cargarFormulario();
  const pestana = location.hash.slice(1) || leerLocal("tormenta.pestana");
  if (pestana) document.querySelector(`.pestanas button[data-tab="${pestana}"]`)?.click();
  cambio();
})();
