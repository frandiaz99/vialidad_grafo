"use strict";

let obra = null;        // obra en edición (mismo formato que json_io.obra_a_dict)
let resultados = null;  // última respuesta de /api/calcular

const $ = (s) => document.querySelector(s);
const CAMPOS_SECCION = {
  C: ["pendiente", "diametro"],
  R: ["pendiente", "base", "tirante", "h1", "presion"],
  T: ["pendiente", "base", "tirante", "talud", "h1"],
};

// ---------------------------------------------------------------- utilidades
function mensaje(texto, error = false) {
  const m = $("#mensaje");
  m.textContent = texto;
  m.classList.toggle("error", error);
  m.hidden = !texto;
  if (texto && !error) setTimeout(() => { if (m.textContent === texto) m.hidden = true; }, 5000);
}
const num = (v) => (v === "" || v === null || v === undefined || isNaN(Number(v)) ? null : Number(v));
const fmt = (v, d = 2) => (v === null || v === undefined ? "" : Number(v).toFixed(d));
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
  const a = el("a", { href: URL.createObjectURL(blob), download: nombre ? decodeURIComponent(nombre[1]) : "obra.xlsx" });
  document.body.append(a); a.click(); a.remove();
}
function guardarLocal() {
  try { localStorage.setItem("racional.obra", JSON.stringify(obra)); } catch (_) { /* sin almacenamiento */ }
}
function invalidar() {
  resultados = null;
  $("#btn-resultados").disabled = true;
  $("#btn-pdf").disabled = true;
  guardarLocal();
}

// ---------------------------------------------------------------- isócronas
function esSimple(iso) {
  return iso.length === 0 || (iso.length === 2 && iso[0][1] === 0 && iso[0][2] === iso[1][2] && iso[0][0] < iso[1][0]);
}
function isoTexto(iso) { return iso.map((p) => p.join(":")).join("; "); }
function isoDesdeTexto(t) {
  return t.split(/[;\n]/).map((s) => s.trim()).filter(Boolean).map((s) => {
    const p = s.split(/[:\s]+/).map(Number);
    if (p.length !== 3 || p.some(isNaN)) throw new Error(`Punto inválido: "${s}" (usar T:A:C)`);
    return p;
  }).sort((a, b) => a[0] - b[0]);
}

// ---------------------------------------------------------------- tabla de datos
function inputNum(valor, onchange, cls = "", placeholder = null) {
  return el("input", { type: "number", step: "any", value: valor ?? "", class: cls, placeholder,
    title: placeholder !== null ? `Si queda vacío se usa ${placeholder} (con aviso)` : null,
    onchange: (e) => onchange(num(e.target.value)) });
}
function inputTxt(valor, onchange, cls = "txt") {
  return el("input", { type: "text", value: valor ?? "", class: cls, onchange: (e) => onchange(e.target.value) });
}

function filaNodo(n, idx) {
  const s = n.seccion;
  const tr = el("tr");
  const td = (...h) => { const c = el("td", {}, ...h); tr.append(c); return c; };

  td(inputNum(n.id, (v) => { n.id = v; invalidar(); }, "corto"));
  td(inputTxt(n.anteriores.join(", "), (v) => {
    n.anteriores = v.split(/[,;\s]+/).filter(Boolean).map(Number).filter((x) => !isNaN(x));
    invalidar();
  }, "corto"));
  td(inputTxt(n.conducto, (v) => { n.conducto = v; guardarLocal(); }));
  td(inputTxt(n.cuenca, (v) => { n.cuenca = v; guardarLocal(); }, "corto"));
  td(inputTxt(n.tramo, (v) => { n.tramo = v; guardarLocal(); }, "corto"));
  td(inputNum(n.longitud, (v) => { n.longitud = v ?? 0; invalidar(); }));

  if (esSimple(n.isocronas)) {
    const [p0, p1] = n.isocronas.length ? n.isocronas : [[null, 0, null], [null, null, null]];
    const vals = { tini: p0[0], tc: p1[0], a: p1[1], c: p1[2] };
    const actualizar = () => {
      const tini = vals.tini ?? obra.parametros.t_inicio ?? 5;
      if (vals.tc === null && vals.a === null) n.isocronas = [];
      else n.isocronas = [[tini, 0, vals.c], [vals.tc ?? tini + 1, vals.a ?? 0, vals.c]];
      invalidar();
    };
    for (const k of ["tini", "tc", "a", "c"]) td(inputNum(vals[k], (v) => { vals[k] = v; actualizar(); }, "corto"));
  } else {
    const c = el("td", { colspan: 4, class: "iso" }, `${n.isocronas.length} isócronas: ${isoTexto(n.isocronas)}`);
    tr.append(c);
  }

  const sel = el("select", { onchange: (e) => { s.tipo = e.target.value; invalidar(); renderDatos(); } },
    ...["C", "R", "T"].map((t) => el("option", { value: t, selected: s.tipo === t }, t)));
  td(sel);
  td(inputNum(s.nc, (v) => { s.nc = v; invalidar(); }, "corto", 1));
  td(inputNum(s.n, (v) => { s.n = v; invalidar(); }, "corto", 0.013));
  const activos = CAMPOS_SECCION[s.tipo] || [];
  for (const k of ["pendiente", "diametro", "base", "tirante", "talud", "h1"]) {
    const activo = activos.includes(k);
    const i = inputNum(activo ? s[k] : null, (v) => { s[k] = v; invalidar(); e_marcar(); }, "corto");
    i.disabled = !activo;
    const e_marcar = () => i.classList.toggle("incognita", activo && k !== "h1" && (s[k] === null || s[k] === undefined));
    e_marcar();
    td(i);
  }
  const chk = el("input", { type: "checkbox", checked: !!s.presion, onchange: (e) => { s.presion = e.target.checked; invalidar(); } });
  chk.disabled = s.tipo !== "R";
  td(chk);
  td(inputNum(n.v_fija, (v) => { n.v_fija = v; invalidar(); }, "corto"));
  td(inputNum(n.tv_fijo, (v) => { n.tv_fijo = v; invalidar(); }, "corto"));

  td(
    el("button", { title: "Editar isócronas (T:A:C)", onclick: () => {
      const t = prompt("Isócronas de la subcuenca propia, puntos T:A:C separados por ';'\n(T en min, A en ha acumuladas, C coeficiente)", isoTexto(n.isocronas));
      if (t === null) return;
      try { n.isocronas = isoDesdeTexto(t); invalidar(); renderDatos(); } catch (e) { mensaje(e.message, true); }
    } }, "⋯"),
    el("button", { title: "Eliminar nodo", onclick: () => { obra.nodos.splice(idx, 1); invalidar(); renderDatos(); } }, "✕"),
  );
  return tr;
}

function renderDatos() {
  const tb = $("#tabla-nodos tbody");
  tb.replaceChildren(...obra.nodos.map(filaNodo));
}

// ---------------------------------------------------------------- lluvia y parámetros
function renderParametros() {
  $("#nombre").value = obra.nombre || "";
  const p = obra.parametros;
  $("#p-modo").value = p.modo_tv;
  $("#p-tv").value = p.tv_constante;
  $("#p-dllv").value = p.duracion_lluvia;
  $("#p-tini").value = p.t_inicio;
  $("#p-dmin").value = p.diametro_min;
  $("#p-paso").value = p.paso_comercial;
  const ll = obra.lluvia || {};
  const c = ll.coeficientes || [null, null, null];
  $("#ll-a").value = c[0] ?? ""; $("#ll-b").value = c[1] ?? ""; $("#ll-c").value = c[2] ?? "";
  $("#ll-tabla").textContent = ll.coeficientes ? ""
    : ll.valores ? `Se usa una tabla de ${ll.valores.length} valores (${ll.nombre || "importada"}${ll.formula ? " — " + ll.formula : ""}). Completá a y b para reemplazarla por la fórmula.`
    : "Sin curva de lluvia.";
  graficoLluvia();
}

function valoresLluvia() {
  const ll = obra.lluvia || {};
  if (ll.coeficientes && ll.coeficientes[0] !== null && ll.coeficientes[1] !== null) {
    const [a, b, c] = ll.coeficientes;
    return Array.from({ length: obra.parametros.duracion_lluvia || 240 }, (_, i) => a * Math.pow(i + 1, b) - (c || 0));
  }
  return ll.valores || [];
}

function enlazarParametros() {
  const p = () => obra.parametros;
  const on = (sel, f) => $(sel).addEventListener("change", (e) => { f(e.target.value); invalidar(); graficoLluvia(); });
  on("#nombre", (v) => { obra.nombre = v; });
  on("#p-modo", (v) => { p().modo_tv = v; });
  // vacío = valor por defecto; el servidor avisa cuando lo usa
  on("#p-tv", (v) => { p().tv_constante = num(v); });
  on("#p-dllv", (v) => { p().duracion_lluvia = num(v); });
  on("#p-tini", (v) => { p().t_inicio = num(v); });
  on("#p-dmin", (v) => { p().diametro_min = num(v); });
  on("#p-paso", (v) => { p().paso_comercial = num(v); });
  for (const [k, sel] of [[0, "#ll-a"], [1, "#ll-b"], [2, "#ll-c"]]) {
    on(sel, (v) => {
      obra.lluvia = obra.lluvia || {};
      const c = obra.lluvia.coeficientes || [null, null, 0];
      c[k] = num(v);
      obra.lluvia.coeficientes = c[0] === null && c[1] === null ? null : c;
      renderParametros();
    });
  }
}

// ---------------------------------------------------------------- gráficos SVG
function grafico(svg, series, { xlabel = "", ylabel = "", marcas = [] } = {}) {
  const [W, H] = svg.viewBox.baseVal ? [svg.viewBox.baseVal.width, svg.viewBox.baseVal.height] : [600, 260];
  const m = { l: 56, r: 14, t: 12, b: 38 };
  const xs = series.flatMap((s) => s.x), ys = series.flatMap((s) => s.y).concat(marcas.map((k) => k.y));
  if (!xs.length) { svg.replaceChildren(); return; }
  const xmin = Math.min(...xs), xmax = Math.max(...xs), ymax = Math.max(...ys, 1e-9) * 1.08;
  const X = (x) => m.l + (x - xmin) / (xmax - xmin || 1) * (W - m.l - m.r);
  const Y = (y) => H - m.b - y / ymax * (H - m.t - m.b);
  const ns = "http://www.w3.org/2000/svg";
  const e = (tag, a, txt) => { const n = document.createElementNS(ns, tag); for (const k in a) n.setAttribute(k, a[k]); if (txt !== undefined) n.textContent = txt; return n; };
  const hijos = [];
  const pasoY = niceStep(ymax / 5);
  for (let y = 0; y <= ymax; y += pasoY) {
    hijos.push(e("line", { x1: m.l, x2: W - m.r, y1: Y(y), y2: Y(y), class: "eje", "stroke-width": y === 0 ? 1 : 0.5 }));
    hijos.push(e("text", { x: m.l - 6, y: Y(y) + 4, "text-anchor": "end" }, +y.toFixed(4)));
  }
  const pasoX = niceStep((xmax - xmin) / 8);
  for (let x = Math.ceil(xmin / pasoX) * pasoX; x <= xmax; x += pasoX) {
    hijos.push(e("text", { x: X(x), y: H - m.b + 16, "text-anchor": "middle" }, x));
  }
  hijos.push(e("text", { x: (W + m.l) / 2, y: H - 4, "text-anchor": "middle" }, xlabel));
  hijos.push(e("text", { x: 12, y: H / 2, transform: `rotate(-90 12 ${H / 2})`, "text-anchor": "middle" }, ylabel));
  for (const s of series) {
    const d = s.x.map((x, i) => `${i ? "L" : "M"}${X(x).toFixed(1)},${Y(s.y[i]).toFixed(1)}`).join("");
    hijos.push(e("path", { d, class: s.clase || "serie" }));
  }
  for (const k of marcas) {
    hijos.push(e("circle", { cx: X(k.x), cy: Y(k.y), r: 4.5, class: k.clase || "punto" }));
    hijos.push(e("text", { x: X(k.x) + 8, y: Y(k.y) - 8 }, k.texto || ""));
  }
  svg.replaceChildren(...hijos);
}
function niceStep(v) {
  const p = Math.pow(10, Math.floor(Math.log10(v || 1)));
  for (const f of [1, 2, 2.5, 5, 10]) if (f * p >= v) return f * p;
  return 10 * p;
}
function graficoLluvia() {
  const v = valoresLluvia();
  grafico($("#graf-lluvia"), [{ x: v.map((_, i) => i + 1), y: v }], { xlabel: "Duración d (min)", ylabel: "I (mm/h)" });
}

// ---------------------------------------------------------------- resultados
function renderResultados() {
  const tb = $("#tabla-res tbody");
  $("#res-vacio").hidden = !!resultados;
  if (!resultados) { tb.replaceChildren(); return; }
  const tramo = Object.fromEntries(obra.nodos.map((n) => [n.id, n.tramo]));
  tb.replaceChildren(...resultados.nodos.map((r) => {
    const h = r.hidraulica || {}, c = r.clasico || {};
    const dif = c.q ? ((r.q_max - c.q) / c.q * 100) : null;
    const tdn = (v) => el("td", { class: "num" }, v);
    return el("tr", { class: "clic", title: "Ver hidrograma", onclick: () => { $("#sel-nodo").value = r.id; mostrarTab("hidrograma"); graficoHidrograma(); } },
      tdn(r.id), el("td", {}, tramo[r.id] || ""), tdn(fmt(r.area, 2)),
      tdn(fmt(r.q_max, 3)), tdn(r.t_q_max), el("td", {}, h.tipo || ""), tdn(h.nc ?? ""), tdn(fmt(h.dimension, 2)),
      tdn(fmt(h.tirante, 2)), tdn(fmt(h.velocidad, 2)), tdn(fmt(h.pendiente, 2)),
      el("td", { class: "num", title: `Origen del retardo: ${r.origen_tv}` }, `${r.tr}${r.origen_tv && r.origen_tv !== "L/V" ? " *" : ""}`),
      tdn(fmt(r.q_sumidero, 1)),
      el("td", {}, h.presion ? "SÍ" : ""),
      tdn(fmt(c.q, 3)), tdn(c.tc ?? ""), tdn(dif === null ? "" : dif.toFixed(1)),
      el("td", { class: "avisos" }, [...new Set([...(r.avisos || []), ...(c.avisos || [])])].join("; ")));
  }));
  const sel = $("#sel-nodo");
  const actual = sel.value;
  sel.replaceChildren(...resultados.nodos.map((r) => el("option", { value: r.id }, `Nodo ${r.id}${tramo[r.id] ? " — " + tramo[r.id] : ""}`)));
  if (actual && resultados.nodos.some((r) => String(r.id) === actual)) sel.value = actual;
  graficoHidrograma();
}

function graficoHidrograma() {
  if (!resultados) return;
  const r = resultados.nodos.find((x) => String(x.id) === $("#sel-nodo").value) || resultados.nodos[0];
  if (!r) return;
  const x = r.q.map((_, i) => i + 1);
  const marcas = [{ x: r.t_q_max, y: r.q_max, texto: `Qmáx ${fmt(r.q_max, 3)} m³/s en ${r.t_q_max} min` }];
  if (r.clasico && r.clasico.tc) marcas.push({ x: r.clasico.tc, y: r.clasico.q, clase: "punto2", texto: `clásico ${fmt(r.clasico.q, 3)}` });
  grafico($("#graf-hid"), [{ x, y: r.q }], { xlabel: "Duración de la lluvia t (min)", ylabel: "Q (m³/s)", marcas });
  const n = obra.nodos.find((k) => k.id === r.id);
  $("#hid-info").textContent = `Q(t) = C·A(t)·I(t) / 360 para el nodo ${r.id}` +
    (n && n.anteriores.length ? ` (recibe de ${n.anteriores.join(", ")})` : "") +
    `. Área acumulada ${fmt(r.area, 2)} ha. Punto naranja: método clásico (Tc = ${r.clasico?.tc ?? "-"} min).`;
}

// ---------------------------------------------------------------- pestañas y acciones
function mostrarTab(t) {
  document.querySelectorAll(".pestanas button").forEach((b) => b.classList.toggle("activa", b.dataset.tab === t));
  document.querySelectorAll(".tab").forEach((s) => s.classList.toggle("activa", s.id === `tab-${t}`));
}

function cargar(o, texto) {
  obra = o;
  resultados = null;
  $("#btn-resultados").disabled = true;
  $("#btn-pdf").disabled = true;
  renderParametros(); renderDatos(); renderResultados();
  guardarLocal();
  const av = o.avisos_carga || [];
  if (texto) mensaje(texto + (av.length ? "\nValores por defecto usados:\n" + av.join("\n") : ""));
}

async function calcular() {
  try {
    const r = await postJSON("/api/calcular", obra);
    resultados = await r.json();
    $("#btn-resultados").disabled = false;
    $("#btn-pdf").disabled = false;
    renderResultados();
    mostrarTab("resultados");
    const avisos = resultados.nodos.filter((n) => n.avisos.length).length;
    const obraAv = resultados.avisos_obra || [];
    mensaje(`${resultados.nodos.length} nodos calculados` + (avisos ? ` — ${avisos} con avisos (ver columna Avisos)` : "") +
      (obraAv.length ? "\n" + obraAv.join("\n") : ""), false);
  } catch (e) { mensaje(e.message, true); }
}

async function renderConstantes() {
  try {
    const lista = await (await api("/api/constantes")).json();
    $("#tabla-constantes tbody").replaceChildren(...lista.map((c) =>
      el("tr", {}, el("td", {}, c.nombre), el("td", { class: "num" }, `${c.valor}${c.unidad ? " " + c.unidad : ""}`), el("td", {}, c.origen))));
  } catch (_) { /* informativo */ }
}

function iniciar() {
  renderConstantes();
  document.querySelectorAll(".pestanas button").forEach((b) => b.addEventListener("click", () => mostrarTab(b.dataset.tab)));
  enlazarParametros();
  $("#sel-nodo").addEventListener("change", graficoHidrograma);
  $("#btn-calcular").addEventListener("click", calcular);
  $("#btn-nueva").addEventListener("click", async () => {
    if (obra && obra.nodos.length && !confirm("¿Descartar la obra actual y empezar desde el ejemplo?")) return;
    cargar(await (await api("/api/plantilla")).json(), "Ejemplo cargado (Libro1).");
  });
  $("#btn-agregar").addEventListener("click", () => {
    const ult = obra.nodos[obra.nodos.length - 1];
    const id = Math.max(0, ...obra.nodos.map((n) => n.id || 0)) + 1;
    obra.nodos.push({ id, conducto: "", cuenca: "", tramo: "", longitud: ult ? ult.longitud : 100, anteriores: [], isocronas: [],
      v_fija: null, tv_fijo: null,
      seccion: ult ? { ...ult.seccion } : { tipo: "C", nc: 1, n: 0.013, pendiente: 2, diametro: null, base: null, tirante: null, talud: null, presion: false, h1: null } });
    invalidar(); renderDatos();
  });
  $("#btn-guardar").addEventListener("click", () => descargar("/api/exportar/obra", obra).catch((e) => mensaje(e.message, true)));
  $("#btn-resultados").addEventListener("click", () => descargar("/api/exportar/resultados", obra).catch((e) => mensaje(e.message, true)));
  $("#btn-pdf").addEventListener("click", () => descargar("/api/exportar/pdf", obra).catch((e) => mensaje(e.message, true)));
  $("#in-excel").addEventListener("change", async (e) => {
    const f = e.target.files[0]; if (!f) return;
    const fd = new FormData(); fd.append("archivo", f);
    try { cargar(await (await api("/api/importar", { method: "POST", body: fd })).json(), `Planilla "${f.name}" cargada.`); }
    catch (err) { mensaje(err.message, true); }
    e.target.value = "";
  });
  $("#btn-legacy").addEventListener("click", () => $("#dlg-legacy").showModal());
  $("#dlg-legacy").addEventListener("close", async () => {
    if ($("#dlg-legacy").returnValue !== "ok") return;
    const files = $("#in-legacy").files;
    if (!files.length) return;
    const fd = new FormData();
    for (const f of files) fd.append("archivos", f);
    fd.append("mtr_de_izq", $("#chk-izq").checked ? "1" : "0");
    try { cargar(await (await api("/api/importar-legacy", { method: "POST", body: fd })).json(), `Obra importada (${files.length} archivos).`); }
    catch (err) { mensaje(err.message, true); }
    $("#in-legacy").value = "";
  });

  let guardada = null;
  try { guardada = JSON.parse(localStorage.getItem("racional.obra") || "null"); } catch (_) { guardada = null; }
  if (guardada && guardada.nodos) cargar(guardada);
  else api("/api/plantilla").then((r) => r.json()).then((o) => cargar(o)).catch((e) => mensaje(e.message, true));
}

iniciar();
