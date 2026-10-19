"use strict";

let obra = null;        // obra en edición (mismo formato que json_io.obra_a_dict)
let resultados = null;  // última respuesta de /api/calcular
let sucio = false;      // hay cambios sin guardar en Excel
let filtro = null;      // Set de ids visibles; null = todos
let modoFiltro = "todos";  // botón rápido activo: todos | finales | ninguno | null (selección propia)
const colorDe = new Map();  // nodo -> slot de color (1..8), estable mientras siga seleccionado
let seleccionado = null;    // nodo elegido en la pestaña Datos (tabla o red)
let errorCalculo = null;    // último error del cálculo automático
let desactualizado = false; // los resultados en pantalla no corresponden a los datos actuales
let version = 0;            // aumenta con cada cambio de datos
let temporizador = null, calculando = false, repetir = false;
const ESPERA_CALCULO = 700; // ms después del último cambio

const $ = (s) => document.querySelector(s);
const MAX_COLORES = 8;
const CAMPOS_SECCION = {
  C: ["pendiente", "diametro"],
  R: ["pendiente", "base", "tirante", "h1"],
  T: ["pendiente", "base", "tirante", "talud", "h1"],
};

// ---------------------------------------------------------------- utilidades
function mensaje(texto, error = false) {
  const m = $("#mensaje");
  m.textContent = texto;
  m.classList.toggle("error", error);
  m.hidden = !texto;
  if (texto && !error) setTimeout(() => { if (m.textContent === texto) m.hidden = true; }, 8000);
}
const num = (v) => (v === "" || v === null || v === undefined || isNaN(Number(v)) ? null : Number(v));
const fmt = (v, d = 2) => (v === null || v === undefined || v === "" ? "" : Number(v).toFixed(d));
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
  const a = el("a", { href: URL.createObjectURL(blob), download: nombre ? decodeURIComponent(nombre[1]) : "obra.xlsx" });
  document.body.append(a); a.click(); a.remove();
}
function guardarLocal() { if (obra) escribirLocal("racional.obra", JSON.stringify(obra)); }
function invalidar() {
  // los resultados anteriores siguen a la vista, marcados como desactualizados, hasta el recálculo
  version++;
  sucio = true;
  desactualizado = true;
  $("#btn-resultados").disabled = true;
  $("#btn-pdf").disabled = true;
  guardarLocal();
  estado();
  clearTimeout(temporizador);
  temporizador = setTimeout(() => calcular({ silencioso: true }), ESPERA_CALCULO);
}

function estado() {
  const e = $("#estado");
  let texto = "", clase = "";
  if (!obra || !obra.nodos.length) texto = "Sin nodos";
  else if (calculando) { texto = "Calculando…"; clase = "trabajando"; }
  else if (errorCalculo) { texto = `Error: ${errorCalculo}`; clase = "error"; }
  else if (desactualizado) { texto = "Cambios sin calcular…"; clase = "trabajando"; }
  else if (resultados) {
    const n = resultados.nodos.filter((r) => r.avisos.length).length;
    texto = `Actualizado · lluvia ${resultados.lluvia}${n ? ` · ${n} con avisos` : ""}`;
    clase = n ? "aviso" : "ok";
  }
  e.textContent = texto;
  e.title = texto;
  e.className = `estado ${clase}`;
}

// ---------------------------------------------------------------- inicio
function obraVacia() {
  return {
    nombre: "Obra nueva",
    parametros: { duracion_lluvia: 240, t_inicio: 5, diametro_min: 0, paso_comercial: 0.1 },
    lluvia: { seleccion: "R=2", curvas: [{ nombre: "R=2", formula: "", coeficientes: [343, -0.481, 12], valores: [] }] },
    nodos: [],
  };
}

function mostrarInicio() {
  clearTimeout(temporizador);
  $("#inicio").hidden = false;
  $("#trabajo").hidden = true;
  $("#acciones-obra").hidden = true;
  $("#obra-nombre").hidden = true;
  let guardada = null;
  try { guardada = JSON.parse(leerLocal("racional.obra") || "null"); } catch (_) { guardada = null; }
  const cont = $("#op-continuar");
  cont.hidden = !(guardada && guardada.nodos);
  if (guardada && guardada.nodos) {
    $("#op-continuar-detalle").textContent = `«${guardada.nombre || "sin nombre"}» (${guardada.nodos.length} nodos), la última obra abierta en este equipo`;
    cont.onclick = () => cargar(guardada, "Obra recuperada.");
  }
}

function normalizarLluvia(o) {
  const ll = o.lluvia;
  if (ll && !ll.curvas) {
    const nombre = ll.nombre || "Curva";
    o.lluvia = { seleccion: nombre, curvas: [{ ...ll, nombre }] };
  }
  if (!o.lluvia) o.lluvia = { seleccion: null, curvas: [] };
}

function cargar(o, texto) {
  normalizarLluvia(o);
  obra = o;
  modoFiltro = "todos";
  obra.nodos.forEach((n) => { n.v_fija ??= null; n.tv_fijo ??= null; });
  resultados = null;
  errorCalculo = null;
  desactualizado = false;
  sucio = false;
  filtro = null;
  colorDe.clear();
  seleccionado = nodosFinales()[0] ?? obra.nodos[0]?.id ?? null;
  $("#inicio").hidden = true;
  $("#trabajo").hidden = false;
  $("#acciones-obra").hidden = false;
  $("#obra-nombre").hidden = false;
  $("#btn-resultados").disabled = true;
  $("#btn-pdf").disabled = true;
  renderParametros(); renderDatos(); renderFiltro(); renderResultados(); renderAvisosObra();
  mostrarTab("datos");
  guardarLocal();
  calcular({ silencioso: true });
  const av = o.avisos_carga || [];
  if (texto) mensaje(texto + (av.length ? "\nValores por defecto usados:\n" + av.join("\n") : ""));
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
function inputTxt(valor, onchange, cls = "txt", placeholder = "") {
  return el("input", { type: "text", value: valor ?? "", class: cls, placeholder, onchange: (e) => onchange(e.target.value) });
}

/** Rótulo del tramo: el cargado o, si no hay, el que sale de la red ("3-10": el 3 descarga en el 10). */
function tramoAuto(id) {
  const abajo = obra.nodos.find((k) => k.anteriores.includes(id));
  return abajo ? `${id}-${abajo.id}` : "";
}
function tramoDe(n) { return n.tramo || tramoAuto(n.id); }

function filaNodo(n, idx) {
  const s = n.seccion;
  const tr = el("tr", { class: n.id === seleccionado ? "seleccionada" : "" });
  // clic o foco en cualquier celda de la fila selecciona el nodo
  tr.addEventListener("focusin", () => seleccionar(n.id));
  tr.addEventListener("click", () => seleccionar(n.id));
  const td = (...h) => { const c = el("td", {}, ...h); tr.append(c); return c; };

  td(inputNum(n.id, (v) => { n.id = v; invalidar(); }, "corto"));
  td(inputTxt(n.anteriores.join(", "), (v) => {
    n.anteriores = v.split(/[,;\s]+/).filter(Boolean).map(Number).filter((x) => !isNaN(x));
    invalidar();
  }, "corto"));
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
    tr.append(el("td", { colspan: 4, class: "iso" }, `${n.isocronas.length} isócronas: ${isoTexto(n.isocronas)}`));
  }

  td(el("select", { onchange: (e) => { s.tipo = e.target.value; invalidar(); renderDatos(); } },
    ...["C", "R", "T"].map((t) => el("option", { value: t, selected: s.tipo === t }, t))));
  td(inputNum(s.nc, (v) => { s.nc = v; invalidar(); }, "corto", 1));
  td(inputNum(s.n, (v) => { s.n = v; invalidar(); }, "corto", 0.013));
  const activos = CAMPOS_SECCION[s.tipo] || [];
  let chk = null;
  for (const k of ["pendiente", "diametro", "base", "tirante", "talud", "h1"]) {
    const activo = activos.includes(k);
    const i = inputNum(activo ? s[k] : null, (v) => {
      s[k] = v; invalidar(); marcar();
      if (k === "pendiente" && chk) actualizarPresion();
    }, "corto");
    i.disabled = !activo;
    const marcar = () => i.classList.toggle("incognita", activo && k !== "h1" && (s[k] === null || s[k] === undefined));
    marcar();
    td(i);
  }
  // "S a presión": opción de cálculo solo en rectangulares con la pendiente como incógnita
  const celda = td();
  const actualizarPresion = () => {
    const habil = s.pendiente === null || s.pendiente === undefined;
    chk.disabled = !habil;
    chk.title = habil ? "Calcular la pendiente a sección llena (a presión)" : "Solo se usa si la pendiente está vacía (es la incógnita)";
  };
  if (s.tipo === "R") {
    chk = el("input", { type: "checkbox", checked: !!s.presion, onchange: (e) => { s.presion = e.target.checked; invalidar(); } });
    celda.append(chk);
    actualizarPresion();
  } else {
    celda.title = s.tipo === "C"
      ? "En circulares la condición a presión es un resultado: se marca si el caño dado no alcanza"
      : "No aplica a trapeciales";
    celda.className = "na";
    celda.textContent = "—";
  }
  td(inputNum(n.v_fija, (v) => { n.v_fija = v; invalidar(); }, "corto"));
  td(inputNum(n.tv_fijo, (v) => { n.tv_fijo = v; invalidar(); }, "corto"));
  // rótulos: solo se muestran en las planillas, no intervienen en el cálculo
  td(inputTxt(n.conducto, (v) => { n.conducto = v; sucio = true; guardarLocal(); }));
  td(inputTxt(n.cuenca, (v) => { n.cuenca = v; sucio = true; guardarLocal(); }, "corto"));
  td(inputTxt(n.tramo, (v) => { n.tramo = v; sucio = true; guardarLocal(); }, "corto", tramoAuto(n.id)));

  td(
    el("button", { title: "Editar isócronas (T:A:C)", onclick: () => {
      const t = prompt("Isócronas de la subcuenca propia, puntos T:A:C separados por ';'\n(T en min, A en ha acumuladas, C coeficiente)", isoTexto(n.isocronas));
      if (t === null) return;
      try { n.isocronas = isoDesdeTexto(t); invalidar(); renderDatos(); } catch (e) { mensaje(e.message, true); }
    } }, "⋯"),
    el("button", { title: "Eliminar nodo", onclick: (e) => {
      e.stopPropagation();
      obra.nodos.splice(idx, 1);
      if (n.id === seleccionado) seleccionado = nodosFinales()[0] ?? obra.nodos[0]?.id ?? null;
      invalidar(); renderDatos(); renderFiltro(); renderPanelDatos();
    } }, "✕"),
  );
  return tr;
}

function renderDatos() {
  $("#tabla-nodos tbody").replaceChildren(...obra.nodos.map(filaNodo));
}

function marcarFila(desplazar = false) {
  const filas = $("#tabla-nodos tbody").children;
  obra.nodos.forEach((n, i) => {
    const sel = n.id === seleccionado;
    filas[i]?.classList.toggle("seleccionada", sel);
    if (sel && desplazar) filas[i].scrollIntoView({ block: "nearest", behavior: "smooth" });
  });
}

function seleccionar(id, { desplazar = false } = {}) {
  if (id === seleccionado) return;
  seleccionado = id;
  marcarFila(desplazar);
  renderPanelDatos();
}

// ---------------------------------------------------------------- lluvia y parámetros
// Régimen de lluvias de Capital Federal (valores de referencia): I = a·d^b − c
const LLUVIAS_CAPITAL = [
  { r: 2, a: 343.0, b: -0.481, c: 12.0 }, { r: 5, a: 412.9, b: -0.442, c: 19.8 },
  { r: 10, a: 459.9, b: -0.424, c: 25.6 }, { r: 25, a: 520.0, b: -0.405, c: 33.5 },
  { r: 50, a: 564.9, b: -0.394, c: 39.7 }, { r: 100, a: 609.7, b: -0.384, c: 46.1 },
];
const OPCION_FORMULA = "__formula__";

/** La curva de fórmula de la obra (a lo sumo una). */
function curvaFormula() { return obra.lluvia.curvas.find((c) => c.coeficientes); }
function recurrenciaDe(nombre) { const m = /R\s*=\s*(\d+)/i.exec(nombre || ""); return m ? +m[1] : null; }
function capitalDe(r) { return LLUVIAS_CAPITAL.find((x) => x.r === r) || LLUVIAS_CAPITAL[0]; }

/** Crea o actualiza la fórmula de la obra y la deja seleccionada. Las tablas de la obra no se tocan. */
function asegurarFormula(coef, r) {
  let f = curvaFormula();
  if (!f) { f = { nombre: "", formula: "", coeficientes: [], valores: [] }; obra.lluvia.curvas.push(f); }
  f.coeficientes = [...coef];
  f.formula = "";  // el texto de las planillas vuelve a armarse con a, b, c
  let nombre = r ? `Fórmula R=${r}` : "Fórmula";
  if (obra.lluvia.curvas.some((c) => c !== f && c.nombre === nombre)) nombre += " (a, b, c)";
  f.nombre = nombre;
  obra.lluvia.seleccion = nombre;
}

/** a, b, c de una curva: los de la fórmula o, si es una tabla, los que la reproducen (null si no hay). */
function coefDe(c) { return c ? (c.coeficientes || c.coef_auto || null) : null; }

function renderRegimen() {
  // se resalta la fila de Capital Federal que coincide con la curva en uso (fórmula o tabla), dentro del redondeo
  const coef = coefDe(curvaSel());
  const tol = [0.05, 0.0005, 0.05];
  const enUso = (x) => !!coef && [x.a, x.b, x.c].every((v, k) => Math.abs((coef[k] ?? NaN) - v) <= tol[k]);
  $("#regimen-cf").replaceChildren(...LLUVIAS_CAPITAL.map((x) => {
    const uso = enUso(x);
    return el("tr", { class: uso ? "en-uso" : "" },
      el("td", { class: "num" }, String(x.r)), el("td", { class: "num" }, x.a.toFixed(2)),
      el("td", { class: "num" }, x.b.toFixed(3).replace("-", "−")), el("td", { class: "num" }, x.c.toFixed(1)),
      el("td", {}, uso ? el("span", { class: "etiqueta-uso" }, "En uso")
        : el("button", { type: "button", title: `Calcular con la fórmula de Capital Federal R=${x.r}`,
          onclick: () => { asegurarFormula([x.a, x.b, x.c], x.r); renderParametros(); invalidar(); } }, "Usar")));
  }));
}

function renderParametros() {
  $("#nombre").value = obra.nombre || "";
  const p = obra.parametros;
  $("#p-dllv").value = p.duracion_lluvia ?? "";
  $("#p-tini").value = p.t_inicio ?? "";
  $("#p-dmin").value = p.diametro_min ?? "";
  $("#p-paso").value = p.paso_comercial ?? "";
  const sel = $("#ll-sel");
  const opciones = obra.lluvia.curvas.map((c) => el("option", { value: c.nombre, selected: c === curvaSel() },
    c.coeficientes ? `${c.nombre} (a, b, c)` : `${c.nombre} (tabla)`));
  if (!curvaFormula()) opciones.push(el("option", { value: OPCION_FORMULA }, "Fórmula (a, b, c)…"));
  sel.replaceChildren(...opciones);
  const cur = curvaSel() || {};
  const esFormula = !!cur.coeficientes;
  const f = curvaFormula();
  const c = esFormula ? cur.coeficientes : [null, null, null];
  // a, b, c muestran la curva en uso: los de la fórmula, o vacíos con los de la tabla en gris
  const auto = esFormula ? null : cur.coef_auto;
  for (const [k, id] of [[0, "#ll-a"], [1, "#ll-b"], [2, "#ll-c"]]) {
    $(id).value = esFormula ? (cur.coeficientes[k] ?? "") : "";
    $(id).placeholder = auto ? String(auto[k]) : "";
  }
  $("#ll-r").value = esFormula ? (recurrenciaDe(cur.nombre) ?? "") : "";
  $("#ll-r").placeholder = esFormula ? "" : String(recurrenciaDe(cur.nombre) ?? "");
  $("#ll-ecuacion").value = cur.formula || "";
  $("#ll-ecuacion").placeholder = esFormula && c[0] !== null && c[1] !== null
    ? `I = ${c[0]} x d${c[1]}${c[2] ? " - " + c[2] : ""}` : (cur.ecuacion_auto || "Lluvia de la tabla de intensidades");
  $("#ll-tabla").textContent = !obra.lluvia.curvas.length ? "Sin curva de lluvia."
    : esFormula ? `Se calcula con la fórmula a, b, c${recurrenciaDe(cur.nombre) ? ` (R = ${recurrenciaDe(cur.nombre)} años)` : ""}.`
    : `Se calcula con la tabla ${cur.nombre} (${(cur.valores || []).length} valores). `
      + (auto ? "En gris, la fórmula que la reproduce." : "La tabla no responde a una fórmula a · d^b − c.")
      + (f ? ` La fórmula (${f.nombre.replace(/^Fórmula\s*/, "") || "a, b, c"}) queda guardada.` : "");
  renderRegimen();
  graficoLluvia();
}

function curvaSel() {
  const ll = obra.lluvia;
  return ll.curvas.find((c) => c.nombre === ll.seleccion) || ll.curvas[0];
}

function valoresCurva(c) {
  if (!c) return [];
  if (c.coeficientes && c.coeficientes[0] !== null && c.coeficientes[1] !== null) {
    const [a, b, cc] = c.coeficientes;
    return Array.from({ length: obra.parametros.duracion_lluvia || 240 }, (_, i) => a * Math.pow(i + 1, b) - (cc || 0));
  }
  return c.valores || [];
}

function valoresLluvia() { return valoresCurva(curvaSel()); }

function enlazarParametros() {
  const p = () => obra.parametros;
  const on = (sel, f) => $(sel).addEventListener("change", (e) => { f(e.target.value); invalidar(); graficoLluvia(); });
  on("#nombre", (v) => { obra.nombre = v; });
  on("#ll-sel", (v) => {
    if (v === OPCION_FORMULA) {
      // nueva fórmula con los valores de Capital Federal de la misma recurrencia que estaba elegida (o R=2)
      const x = capitalDe(recurrenciaDe(curvaSel()?.nombre));
      asegurarFormula([x.a, x.b, x.c], x.r);
    } else obra.lluvia.seleccion = v;
    renderParametros();
  });
  on("#ll-r", (v) => {
    const f = curvaFormula();
    const r = num(v);
    if (f) asegurarFormula(f.coeficientes, r);
    else { const x = capitalDe(r); asegurarFormula([x.a, x.b, x.c], r); }
    renderParametros();
  });
  // vacío = valor por defecto; el servidor avisa cuando lo usa
  on("#p-dllv", (v) => { p().duracion_lluvia = num(v); });
  on("#p-tini", (v) => { p().t_inicio = num(v); });
  on("#p-dmin", (v) => { p().diametro_min = num(v); });
  on("#p-paso", (v) => { p().paso_comercial = num(v); });
  // texto de la ecuación: solo se usa en las planillas, no hace falta recalcular
  $("#ll-ecuacion").addEventListener("change", (e) => {
    const cur = curvaSel();
    if (!cur) return;
    cur.formula = e.target.value.trim();
    sucio = true;
    guardarLocal();
  });
  // a, b, c: editar uno pasa a calcular con la fórmula (si no existía, parte de Capital Federal de la misma R)
  for (const [k, sel] of [[0, "#ll-a"], [1, "#ll-b"], [2, "#ll-c"]]) {
    on(sel, (v) => {
      // parte de la curva en uso: la fórmula, la fórmula que reproduce la tabla o Capital Federal de la misma R
      const cur = curvaSel();
      const r = recurrenciaDe(cur?.nombre);
      const x = capitalDe(r);
      const coef = [...(coefDe(cur) || [x.a, x.b, x.c])];
      coef[k] = num(v);
      asegurarFormula(coef, r ?? x.r);
      renderParametros();
    });
  }
}

async function renderConstantes() {
  try {
    const lista = await (await api("/api/constantes")).json();
    $("#tabla-constantes tbody").replaceChildren(...lista.map((c) =>
      el("tr", {}, el("td", {}, c.nombre), el("td", { class: "num" }, `${c.valor}${c.unidad ? " " + c.unidad : ""}`), el("td", {}, c.origen))));
  } catch (_) { /* informativo */ }
}

// ---------------------------------------------------------------- gráfico de líneas (SVG + leyenda y tooltip HTML)
const SVGNS = "http://www.w3.org/2000/svg";
function svgEl(tag, a = {}, txt) {
  const n = document.createElementNS(SVGNS, tag);
  for (const k in a) n.setAttribute(k, a[k]);
  if (txt !== undefined) n.textContent = txt;
  return n;
}
function pasoLindo(v) {
  const p = Math.pow(10, Math.floor(Math.log10(v || 1)));
  for (const f of [1, 2, 2.5, 5, 10]) if (f * p >= v) return f * p;
  return 10 * p;
}
function fmtEje(v, paso) {
  const mant = paso / Math.pow(10, Math.floor(Math.log10(paso)));
  const dec = Math.max(0, Math.ceil(-Math.log10(paso) - 1e-9) + (mant === 2.5 ? 1 : 0));
  return v.toFixed(Math.min(dec, 4));
}

/**
 * series: [{id, nombre, y: [..], slot (1..8) | null (gris), ancho}]  — x = 1..N
 * opciones: {xlabel, ylabel, unidad, verticales: [{x, slot, texto}], puntos: [{x, y, slot}],
 *            leyenda: [{slot | null, texto, guion}], extraTooltip(i) -> [texto], alClic(id)}
 */
function graficoLineas(cont, series, op = {}) {
  cont.replaceChildren();
  if (!series.length || !series[0].y.length) return;
  // el viewBox usa el ancho real para que los textos queden en 12 px en cualquier pantalla
  const W = Math.max(320, Math.round(cont.clientWidth || 900));
  const H = cont.classList.contains("chico")
    ? Math.round(Math.min(300, Math.max(200, W * 0.5)))
    : Math.round(Math.min(440, Math.max(260, W * 0.55)));
  const N = Math.max(...series.map((s) => s.y.length));
  let ymax = Math.max(1e-9, ...series.flatMap((s) => s.y), ...(op.puntos || []).map((p) => p.y));
  const pasoY = pasoLindo(ymax / 5);
  ymax = Math.ceil(ymax / pasoY) * pasoY;
  const etiquetasY = [];
  for (let v = 0; v <= ymax + pasoY / 2; v += pasoY) etiquetasY.push([v, fmtEje(v, pasoY)]);
  const anchoEtiqueta = Math.max(...etiquetasY.map(([, t]) => t.length)) * 7.5;
  const m = { l: Math.round(anchoEtiqueta + 16), r: 16, t: 26, b: 42 };
  const X = (x) => m.l + (x - 1) / Math.max(1, N - 1) * (W - m.l - m.r);
  const Y = (y) => H - m.b - y / ymax * (H - m.t - m.b);

  // leyenda (HTML, fuera del área de dibujo)
  if (op.leyenda && op.leyenda.length) {
    cont.append(el("div", { class: "leyenda" }, ...op.leyenda.map((l) =>
      el("span", { class: "item" }, el("span", { class: `muestra ${l.guion ? "guion" : ""}`, style: `--c: ${l.slot ? `var(--s${l.slot})` : "var(--gris-serie)"}` }), l.texto))));
  }
  const svg = svgEl("svg", { viewBox: `0 0 ${W} ${H}`, class: "grafico", role: "img", "aria-label": op.titulo || "Gráfico" });
  // grilla y ejes
  for (const [v, t] of etiquetasY) {
    svg.append(svgEl("line", { x1: m.l, x2: W - m.r, y1: Y(v), y2: Y(v), class: v === 0 ? "eje base" : "eje" }));
    svg.append(svgEl("text", { x: m.l - 8, y: Y(v) + 4, "text-anchor": "end", class: "tick" }, t));
  }
  const pasoX = pasoLindo((N - 1) / Math.max(2, Math.floor((W - m.l - m.r) / 70)));
  for (let x = pasoX; x <= N; x += pasoX) {
    svg.append(svgEl("line", { x1: X(x), x2: X(x), y1: H - m.b, y2: H - m.b + 4, class: "eje base" }));
    svg.append(svgEl("text", { x: X(x), y: H - m.b + 18, "text-anchor": "middle", class: "tick" }, x));
  }
  svg.append(svgEl("text", { x: m.l, y: 14, class: "titulo-eje" }, op.ylabel || ""));
  svg.append(svgEl("text", { x: W - m.r, y: H - 6, "text-anchor": "end", class: "titulo-eje" }, op.xlabel || ""));

  // verticales (referencias en el tiempo)
  for (const v of op.verticales || []) {
    svg.append(svgEl("line", { x1: X(v.x), x2: X(v.x), y1: m.t, y2: H - m.b, class: "vertical", style: `stroke: var(--s${v.slot})` }));
  }
  // series: primero las grises, después las de color
  const caminos = new Map();
  const ordenadas = [...series].sort((a, b) => (a.slot ? 1 : 0) - (b.slot ? 1 : 0));
  for (const s of ordenadas) {
    const d = s.y.map((y, i) => `${i ? "L" : "M"}${X(i + 1).toFixed(1)},${Y(y).toFixed(1)}`).join("");
    const p = svgEl("path", { d, class: s.slot ? "serie" : "serie gris", style: s.slot ? `stroke: var(--s${s.slot})` : "" });
    caminos.set(s.id, p);
    svg.append(p);
  }
  for (const p of op.puntos || []) {
    svg.append(svgEl("circle", { cx: X(p.x), cy: Y(p.y), r: 5, class: "punto", style: `fill: var(--s${p.slot})` }));
  }

  // capa de interacción: cruz + tooltip
  const cruz = svgEl("line", { y1: m.t, y2: H - m.b, class: "cruz", visibility: "hidden" });
  svg.append(cruz);
  const zona = svgEl("rect", { x: m.l, y: m.t, width: W - m.l - m.r, height: H - m.t - m.b, class: "zona" });
  svg.append(zona);
  const tip = el("div", { class: "tooltip", hidden: true });
  const muchas = series.length > MAX_COLORES;
  let resaltada = null;
  const resaltar = (id) => {
    if (resaltada === id) return;
    if (resaltada !== null) caminos.get(resaltada)?.classList.remove("resaltada");
    resaltada = id;
    if (id !== null) { const p = caminos.get(id); p.classList.add("resaltada"); p.parentNode.insertBefore(p, cruz); }
  };
  const aVista = (ev) => {
    const pt = svg.createSVGPoint(); pt.x = ev.clientX; pt.y = ev.clientY;
    return pt.matrixTransform(svg.getScreenCTM().inverse());
  };
  zona.addEventListener("pointermove", (ev) => {
    const p = aVista(ev);
    const i = Math.min(N - 1, Math.max(0, Math.round((p.x - m.l) / (W - m.l - m.r) * (N - 1))));
    cruz.setAttribute("x1", X(i + 1)); cruz.setAttribute("x2", X(i + 1)); cruz.setAttribute("visibility", "visible");
    const filas = [];
    if (muchas) {
      // la curva más cercana al puntero
      let mejor = null, dist = Infinity;
      for (const s of series) { const d = Math.abs(Y(s.y[i]) - p.y); if (d < dist) { dist = d; mejor = s; } }
      resaltar(mejor.id);
      filas.push([mejor.nombre, `${fmt(mejor.y[i], 3)} ${op.unidad || ""}`, null]);
      if (mejor.detalle) filas.push(["", mejor.detalle, null]);
    } else {
      for (const s of [...series].sort((a, b) => b.y[i] - a.y[i])) filas.push([s.nombre, `${fmt(s.y[i], 3)} ${op.unidad || ""}`, s.slot]);
    }
    for (const t of op.extraTooltip ? op.extraTooltip(i) : []) filas.push(["", t, null]);
    tip.replaceChildren(el("div", { class: "tt-x" }, `t = ${i + 1} min`),
      ...filas.map(([n, v, slot]) => el("div", { class: "tt-fila" },
        slot ? el("span", { class: "muestra", style: `--c: var(--s${slot})` }) : "", el("b", {}, v), " ", n)));
    tip.hidden = false;
    const r = cont.getBoundingClientRect();
    const izq = ev.clientX - r.left + 14;
    tip.style.left = `${Math.min(izq, r.width - tip.offsetWidth - 4)}px`;
    tip.style.top = `${ev.clientY - r.top + 14}px`;
  });
  zona.addEventListener("pointerleave", () => { cruz.setAttribute("visibility", "hidden"); tip.hidden = true; resaltar(null); });
  if (op.alClic) zona.addEventListener("click", () => { if (resaltada !== null) op.alClic(resaltada); });
  const marco = el("div", { class: "marco" }, svg, tip);
  cont.append(marco);
}

function graficoLluvia() {
  // la curva seleccionada en color; las demás recurrencias de la obra en gris
  const cur = curvaSel();
  if (!cur) { $("#graf-lluvia").replaceChildren(); return; }
  const otras = obra.lluvia.curvas.filter((c) => c !== cur);
  const series = [{ id: cur.nombre, nombre: cur.nombre, y: valoresCurva(cur), slot: 1 },
    ...otras.map((c) => ({ id: c.nombre, nombre: c.nombre, y: valoresCurva(c), slot: null }))];
  const leyenda = [{ slot: 1, texto: `${cur.nombre} (seleccionada)` }];
  if (otras.length) leyenda.push({ slot: null, texto: `Otras: ${otras.map((c) => c.nombre).join(", ")}` });
  graficoLineas($("#graf-lluvia"), series,
    { xlabel: "Duración (d) [min]", ylabel: "Intensidad (I) [mm/h]", unidad: "mm/h", titulo: "Curvas de lluvia", leyenda });
}

// ---------------------------------------------------------------- filtro de nodos
function idsObra() { return obra ? obra.nodos.map((n) => n.id) : []; }
function nodosFinales() {
  const descargan = new Set(obra.nodos.flatMap((n) => n.anteriores));
  return idsObra().filter((id) => !descargan.has(id));
}
function aguasArribaDe(id) {
  const porId = new Map(obra.nodos.map((n) => [n.id, n]));
  const out = new Set(), pila = [id];
  while (pila.length) {
    const k = pila.pop();
    if (out.has(k) || !porId.has(k)) continue;
    out.add(k);
    pila.push(...porId.get(k).anteriores);
  }
  return out;
}
function parsearRangos(t) {
  const ids = new Set();
  for (const parte of t.split(/[,;\s]+/).filter(Boolean)) {
    const r = parte.match(/^(\d+)\s*-\s*(\d+)$/);
    if (r) { for (let k = +r[1]; k <= +r[2]; k++) ids.add(k); }
    else if (!isNaN(+parte)) ids.add(+parte);
  }
  return ids;
}
function visibles() {
  const ids = idsObra();
  return filtro === null ? ids : ids.filter((id) => filtro.has(id));
}
function fijarFiltro(conjunto, texto = null, modo = null) {
  filtro = conjunto === null ? null : new Set([...conjunto].filter((id) => idsObra().includes(id)));
  modoFiltro = modo ?? (conjunto === null ? "todos" : null);
  // colores estables: cada nodo conserva su slot mientras siga visible
  const vis = new Set(visibles());
  for (const id of [...colorDe.keys()]) if (!vis.has(id)) colorDe.delete(id);
  if (vis.size <= MAX_COLORES) {
    for (const id of vis) {
      if (colorDe.has(id)) continue;
      const usados = new Set(colorDe.values());
      for (let s = 1; s <= MAX_COLORES; s++) if (!usados.has(s)) { colorDe.set(id, s); break; }
    }
  }
  $("#f-texto").value = texto ?? (filtro === null ? "" : [...filtro].sort((a, b) => a - b).join(", "));
  renderFiltro(); renderResultados(); graficoHidrograma();
}
function renderFiltro() {
  if (!obra) return;
  const ids = idsObra();
  const sel = $("#f-arriba");
  const actual = sel.value;
  sel.replaceChildren(el("option", { value: "" }, "—"), ...ids.map((id) => el("option", { value: id }, `Nodo ${id}`)));
  sel.value = ids.map(String).includes(actual) ? actual : "";
  const vis = new Set(visibles());
  $("#f-casillas").replaceChildren(...ids.map((id) => el("label", {},
    el("input", { type: "checkbox", checked: vis.has(id), onchange: (e) => {
      const s = new Set(visibles());
      if (e.target.checked) s.add(id); else s.delete(id);
      fijarFiltro(s.size === ids.length ? null : s);
    } }), ` ${id}`)));
  $("#f-contador").textContent = `Mostrando ${vis.size} de ${ids.length} nodos`;
  document.querySelectorAll("[data-rapido]").forEach((b) => b.classList.toggle("activo", b.dataset.rapido === modoFiltro));
}
function enlazarFiltro() {
  document.querySelectorAll("[data-rapido]").forEach((b) => b.addEventListener("click", () => {
    $("#f-arriba").value = "";
    if (b.dataset.rapido === "todos") fijarFiltro(null, null, "todos");
    else if (b.dataset.rapido === "ninguno") fijarFiltro(new Set(), null, "ninguno");
    else fijarFiltro(new Set(nodosFinales()), null, "finales");
  }));
  $("#f-texto").addEventListener("change", (e) => {
    $("#f-arriba").value = "";
    const t = e.target.value.trim();
    fijarFiltro(t ? parsearRangos(t) : null, t);
  });
  $("#f-arriba").addEventListener("change", (e) => {
    if (e.target.value === "") fijarFiltro(null);
    else fijarFiltro(aguasArribaDe(+e.target.value));
  });
}

// ---------------------------------------------------------------- resultados
const DESC_RESULTADOS = "Método completo (variable en el tiempo, el del sistema antiguo): el caudal máximo (Qmáx) es el mayor de " +
  "Q(t) = C·A(t)·I(t)/360 para t = 1…240 min, y TQmáx es la duración de lluvia en que ocurre. Mismas columnas que la hoja MUR.";
function seccionTexto(h) {
  if (!h) return "";
  const dim = h.tipo === "C" ? `D ${fmt(h.dimension, 2)}` : `B ${fmt(h.dimension, 2)}`;
  return `${h.tipo}${h.nc > 1 ? " ×" + h.nc : ""} ${dim}`;
}
function renderResultados() {
  $("#vista-desc").textContent = DESC_RESULTADOS + (resultados ? ` Lluvia: ${resultados.lluvia}.` : "");
  const thead = $("#tabla-res thead"), tb = $("#tabla-res tbody");
  $("#res-vacio").hidden = !!resultados;
  if (!resultados || !obra) { thead.replaceChildren(); tb.replaceChildren(); return; }
  const tramo = Object.fromEntries(obra.nodos.map((n) => [n.id, tramoDe(n)]));
  const vis = new Set(visibles());
  const filas = resultados.nodos.filter((r) => vis.has(r.id));
  const tdn = (v) => el("td", { class: "num" }, v ?? "");
  const avisos = (lista) => el("td", { class: "avisos" }, [...new Set(lista || [])].join("; "));
  // mismas columnas y orden que la hoja MUR (planilla de resultados del sistema antiguo)
    const cab = ["Nodo", "Tramo", "Tc propio (Tci) [min]", "Área propia (Ai) [ha]", "Área acumulada (Af) [ha]", "Coef. de escorrentía (C)",
      "Caudal máximo (Qmáx) [m³/s]", "Tiempo del máximo (TQmáx) [min]", "Longitud (L) [m]", "Pendiente (S) [‰]", "Rugosidad de Manning (n)",
      "Tipo", "Cantidad (N°)", "Base o diámetro (B / D) [m]", "Altura del conducto (H1) [m]", "Talud (m)", "Velocidad (V) [m/s]",
      "Tirante (h) [m]", "Retardo (TR) [min]", "Caudal del sumidero (Qs) [l/s]", "A presión", "Avisos"];
    const grupos = [["", 11], ["Secciones", 5], ["", 2], ["Adicionales", 4]];
    const fila = (r) => { const h = r.hidraulica || {}; return [
      tdn(r.id), el("td", {}, tramo[r.id] || ""), tdn(r.tc_propio || ""), tdn(fmt(r.area_propia, 2)), tdn(fmt(r.area, 2)), tdn(r.c_propio ? fmt(r.c_propio, 2) : ""),
      tdn(fmt(r.q_max, 3)), tdn(r.t_q_max), tdn(fmt(r.longitud, 2)), tdn(fmt(h.pendiente, 2)), tdn(h.n ?? ""),
      el("td", {}, (h.tipo || "").toLowerCase()), tdn(h.nc ?? ""), tdn(fmt(h.dimension, 2)), tdn(h.h1 ? fmt(h.h1, 2) : ""),
      tdn(h.tipo === "T" ? fmt(h.talud, 2) : ""), tdn(fmt(h.velocidad, 2)), tdn(fmt(h.tirante, 2)),
      el("td", { class: "num", title: `Origen del retardo: ${r.origen_tv}` }, `${r.tr}${r.origen_tv && r.origen_tv !== "L/V" ? " *" : ""}`),
      tdn(fmt(r.q_sumidero, 1)), el("td", {}, h.presion ? "SÍ" : ""), avisos(r.avisos)]; };
  const filasCab = [el("tr", {}, ...cab.map((c) => el("th", {}, c)))];
  filasCab.unshift(el("tr", { class: "grupos" }, ...grupos.map(([t, n]) => el("th", { colspan: n }, t))));
  thead.replaceChildren(...filasCab);
  tb.replaceChildren(...filas.map((r) => el("tr", { class: r.avisos.length ? "clic con-aviso" : "clic", title: "Ver el hidrograma de este nodo",
    onclick: () => { fijarFiltro(new Set([r.id])); mostrarTab("hidrograma"); } }, ...fila(r))));
}

/** Hidrograma de un nodo: Q(t) con su máximo. */
function hidrogramaNodo(cont, r) {
  const int = resultados.intensidad;
  const leyenda = [{ slot: 1, texto: `Caudal Q(t) — caudal máximo (Qmáx) ${fmt(r.q_max, 3)} m³/s en ${r.t_q_max} min` }];
  const verticales = [{ x: r.t_q_max, slot: 1 }];
  const puntos = [{ x: r.t_q_max, y: r.q_max, slot: 1 }];
  graficoLineas(cont, [{ id: r.id, nombre: `Q nodo ${r.id}`, y: r.q, slot: 1 }], {
    xlabel: "Duración de la lluvia (t) [min]", ylabel: "Caudal (Q) [m³/s]", unidad: "m³/s", leyenda, verticales, puntos,
    titulo: `Hidrograma del nodo ${r.id}`, extraTooltip: (i) => [`I = ${fmt(int[i], 1)} mm/h`],
  });
}

function graficoHidrograma() {
  const cont = $("#graf-hid");
  $("#hid-vacio").hidden = !!resultados;
  if (!resultados || !obra) { cont.replaceChildren(); $("#hid-info").textContent = ""; return; }
  const vis = new Set(visibles());
  const nodos = resultados.nodos.filter((r) => vis.has(r.id));
  if (!nodos.length) { cont.replaceChildren(el("p", { class: "nota" }, "No hay nodos seleccionados en el filtro.")); $("#hid-info").textContent = ""; return; }
  if (nodos.length === 1) {
    const r = nodos[0];
    const n = obra.nodos.find((k) => k.id === r.id);
    hidrogramaNodo(cont, r);
    $("#hid-info").textContent = `Nodo ${r.id}${n && n.anteriores.length ? ` (recibe de ${n.anteriores.join(", ")})` : ""}. Área acumulada ${fmt(r.area, 2)} ha.`;
    return;
  }
  const muchos = nodos.length > MAX_COLORES;
  const series = nodos.map((r) => ({
    id: r.id, nombre: `Nodo ${r.id}`, y: r.q, slot: muchos ? null : colorDe.get(r.id),
    detalle: `Qmáx ${fmt(r.q_max, 3)} m³/s en ${r.t_q_max} min`,
  }));
  const leyenda = muchos
    ? [{ slot: null, texto: `${nodos.length} nodos — pasá el mouse por una curva para identificarla; clic para verla sola` }]
    : nodos.map((r) => ({ slot: colorDe.get(r.id), texto: `Nodo ${r.id} — Qmáx ${fmt(r.q_max, 3)} en ${r.t_q_max} min` }));
  graficoLineas(cont, series, {
    xlabel: "Duración de la lluvia t (min)", ylabel: "Q (m³/s)", unidad: "m³/s", leyenda,
    puntos: muchos ? [] : nodos.map((r) => ({ x: r.t_q_max, y: r.q_max, slot: colorDe.get(r.id) })),
    titulo: "Hidrogramas superpuestos", alClic: (id) => fijarFiltro(new Set([id])),
  });
  $("#hid-info").textContent = muchos
    ? "Con más de 8 nodos las curvas se dibujan en gris; filtrá hasta 8 para verlas en color."
    : "Clic en una curva para ver el detalle de ese nodo.";
}

// ---------------------------------------------------------------- diagrama de la red
// Rampa secuencial (un solo tono, claro -> oscuro) para Qmáx; el texto cambia a blanco en los pasos oscuros
const RAMPA = ["#cde2fb", "#9ec5f4", "#6da7ec", "#3987e5", "#256abf", "#184f95", "#0d366b"];

function layoutRed() {
  const porId = new Map(obra.nodos.map((n) => [n.id, n]));
  const anteriores = (id) => (porId.get(id)?.anteriores || []).filter((a) => porId.has(a));
  const pos = new Map();
  const visto = new Set();
  let fila = 0;
  // cada árbol se ubica desde su salida: las hojas ocupan filas sucesivas y cada nodo queda
  // centrado respecto de los que recibe; la columna es la distancia (en tramos) a la salida
  const ubicar = (id, prof) => {
    visto.add(id);
    const hijos = anteriores(id).filter((a) => !visto.has(a));
    let y;
    if (!hijos.length) y = fila++;
    else { const ys = hijos.map((h) => ubicar(h, prof + 1)); y = (Math.min(...ys) + Math.max(...ys)) / 2; }
    pos.set(id, { prof, y });
    return y;
  };
  for (const f of nodosFinales()) { if (!visto.has(f)) { ubicar(f, 0); fila += 0.6; } }
  const sueltos = obra.nodos.map((n) => n.id).filter((id) => !visto.has(id));  // en ciclos
  for (const id of sueltos) { pos.set(id, { prof: 0, y: fila++ }); }
  const profMax = Math.max(0, ...[...pos.values()].map((p) => p.prof));
  return { pos, profMax, filas: Math.max(1, fila), sueltos, anteriores };
}

function renderRed() {
  const cont = $("#graf-red");
  cont.replaceChildren();
  $("#red-leyenda").replaceChildren();
  if (!obra || !obra.nodos.length) { cont.append(el("p", { class: "nota" }, "La obra no tiene nodos.")); return; }
  const { pos, profMax, filas, sueltos, anteriores } = layoutRed();
  const R = 13, DX = 74, DY = 36, M = 28;
  const W = M * 2 + profMax * DX + 2 * R, H = M * 2 + (filas - 1) * DY + 2 * R;
  const X = (id) => M + R + (profMax - pos.get(id).prof) * DX;   // la salida queda a la derecha
  const Y = (id) => M + R + pos.get(id).y * DY;
  const res = resultados ? new Map(resultados.nodos.map((r) => [r.id, r])) : null;
  const qmax = Math.max(1e-9, ...(res ? [...res.values()].map((r) => r.q_max) : []));
  const paso = (q) => Math.min(RAMPA.length - 1, Math.floor(q / qmax * RAMPA.length));
  // el nodo seleccionado y lo que drena a él se ven normales; el resto, atenuado
  const colector = seleccionado !== null && pos.has(seleccionado) ? aguasArribaDe(seleccionado) : new Set(pos.keys());
  const svg = svgEl("svg", { viewBox: `0 0 ${W} ${H}`, width: W, height: H, class: "red", role: "img", "aria-label": "Diagrama de la red" });
  const defs = svgEl("defs");
  const marca = svgEl("marker", { id: "flecha", viewBox: "0 0 10 10", refX: 9, refY: 5, markerWidth: 7, markerHeight: 7, orient: "auto-start-reverse" });
  marca.append(svgEl("path", { d: "M0,0 L10,5 L0,10 z", class: "punta" }));
  defs.append(marca);
  svg.append(defs);

  // tramos: del nodo que descarga (izquierda) al que recibe (derecha); grosor según el caudal del tramo
  for (const n of obra.nodos) {
    for (const a of anteriores(n.id)) {
      const x1 = X(a) + R, y1 = Y(a), x2 = X(n.id) - R - 2, y2 = Y(n.id), xm = (x1 + x2) / 2;
      const q = res?.get(a)?.q_max;
      const ancho = res && q !== undefined ? 1.2 + 4.5 * q / qmax : 1.4;
      const tenue = !(colector.has(a) && colector.has(n.id));
      svg.append(svgEl("path", { d: `M${x1},${y1} C${xm},${y1} ${xm},${y2} ${x2},${y2}`, class: `tramo${tenue ? " tenue" : ""}`,
        "stroke-width": ancho.toFixed(2), "marker-end": "url(#flecha)" }));
    }
  }
  const marco = el("div", { class: "marco" });
  const tip = el("div", { class: "tooltip", hidden: true });
  for (const n of obra.nodos) {
    const r = res?.get(n.id);
    const g = svgEl("g", { class: `nodo${colector.has(n.id) ? "" : " tenue"}${n.id === seleccionado ? " sel" : ""}`, tabindex: 0 });
    const k = r ? paso(r.q_max) : null;
    g.append(svgEl("circle", { cx: X(n.id), cy: Y(n.id), r: R, class: "disco", style: k !== null ? `fill: ${RAMPA[k]}` : "" }));
    g.append(svgEl("text", { x: X(n.id), y: Y(n.id) + 4, "text-anchor": "middle", class: `etiq${k !== null && k >= 3 ? " clara" : ""}` }, n.id));
    const lineas = () => {
      const l = [`Nodo ${n.id}${tramoDe(n) ? " — tramo " + tramoDe(n) : ""}`,
        n.anteriores.length ? `Recibe de ${n.anteriores.join(", ")}` : "Cabecera (no recibe de otros)"];
      if (r) {
        l.push(`Caudal máximo (Qmáx) ${fmt(r.q_max, 3)} m³/s en ${r.t_q_max} min · Área acumulada (Af) ${fmt(r.area, 2)} ha`);
        if (r.hidraulica) l.push(`${seccionTexto(r.hidraulica)} · V ${fmt(r.hidraulica.velocidad, 2)} m/s · retardo ${r.tr} min`);
        if (r.avisos.length) l.push(`${r.avisos.length} aviso(s)`);
      }
      l.push("Clic: seleccionar (resalta lo que drena a este nodo)");
      return l;
    };
    const mostrar = (ev) => {
      tip.replaceChildren(...lineas().map((t, i) => el("div", { class: i ? "tt-fila" : "tt-x" }, t)));
      tip.hidden = false;
      const rc = marco.getBoundingClientRect();
      const bx = ev.clientX ?? (rc.left + X(n.id)), by = ev.clientY ?? (rc.top + Y(n.id));
      tip.style.left = `${Math.max(0, Math.min(bx - rc.left + 14, rc.width - tip.offsetWidth - 4))}px`;
      tip.style.top = `${by - rc.top + 14}px`;
    };
    g.addEventListener("pointermove", mostrar);
    g.addEventListener("focus", mostrar);
    g.addEventListener("pointerleave", () => { tip.hidden = true; });
    g.addEventListener("blur", () => { tip.hidden = true; });
    g.addEventListener("click", () => seleccionar(n.id, { desplazar: true }));
    svg.append(g);
  }
  marco.append(svg, tip);
  cont.append(marco);

  const ley = $("#red-leyenda");
  if (res) {
    ley.append(el("span", { class: "item" }, "Qmáx (m³/s):"),
      el("span", { class: "rampa" }, ...RAMPA.map((c) => el("span", { style: `background: ${c}` }))),
      el("span", { class: "item" }, `0 – ${fmt(qmax, 3)}`),
      el("span", { class: "item" }, "· El grosor de la flecha es el caudal del tramo."));
  } else {
    ley.append(el("span", { class: "item" }, "Calculá para ver los caudales en el diagrama."));
  }
  const ids = new Set(idsObra());
  const faltan = obra.nodos.flatMap((n) => n.anteriores.filter((a) => !ids.has(a)).map((a) => `${n.id} recibe de ${a}, que no existe`));
  const avisos = [...faltan, ...(sueltos.length ? [`Nodos en un ciclo o sin salida: ${sueltos.join(", ")}`] : [])];
  $("#red-avisos").textContent = avisos.join(" · ");
  $("#red-info").textContent = `${obra.nodos.length} nodos · ${nodosFinales().length} salida(s) · ${profMax + 1} niveles · el agua corre hacia la derecha`;
  // que el nodo seleccionado quede a la vista dentro del diagrama
  const gSel = svg.querySelector("g.sel circle");
  if (gSel) {
    const cx = +gSel.getAttribute("cx"), cy = +gSel.getAttribute("cy");
    if (cx < cont.scrollLeft || cx > cont.scrollLeft + cont.clientWidth - 30) cont.scrollLeft = cx - cont.clientWidth / 2;
    if (cy < cont.scrollTop || cy > cont.scrollTop + cont.clientHeight - 30) cont.scrollTop = cy - cont.clientHeight / 2;
  }
}

// ---------------------------------------------------------------- pestaña Datos: red + ficha del nodo
function renderPanelDatos() {
  if (!obra || !$("#tab-datos").classList.contains("activa")) return;
  renderRed();
  renderNodo();
}

function renderNodo() {
  const ficha = $("#nodo-ficha"), graf = $("#nodo-hid");
  const n = obra.nodos.find((k) => k.id === seleccionado);
  $("#btn-nodo-res").disabled = $("#btn-nodo-hid").disabled = !(n && resultados);
  graf.replaceChildren();
  if (!obra.nodos.length) {
    $("#nodo-titulo").textContent = "Nodo";
    ficha.replaceChildren(el("p", { class: "vacio" }, "La obra no tiene nodos. Agregalos con «+ Agregar nodo» o abrí un Excel."));
    return;
  }
  if (!n) {
    $("#nodo-titulo").textContent = "Nodo";
    ficha.replaceChildren(el("p", { class: "vacio" }, "Hacé clic en un nodo del diagrama o en una fila de la tabla."));
    return;
  }
  $("#nodo-titulo").textContent = `Nodo ${n.id}${tramoDe(n) ? " · tramo " + tramoDe(n) : ""}`;
  const r = resultados?.nodos.find((k) => k.id === n.id);
  const partes = [];
  if (errorCalculo) partes.push(el("p", { class: "avisos" }, `No se pudo calcular: ${errorCalculo}`));
  else if (desactualizado) partes.push(el("p", { class: "nota" }, "Recalculando con los datos nuevos…"));
  if (!r) {
    if (!errorCalculo) partes.push(el("p", { class: "vacio" }, "Sin resultados todavía."));
    ficha.replaceChildren(...partes);
    return;
  }
  const h = r.hidraulica || {};
  const dato = (etq, valor, destacado = false) => [el("dt", {}, etq), el("dd", { class: destacado ? "destacado" : "" }, valor)];
  const dl = el("dl", { class: "ficha" },
    ...dato("Caudal máximo (Qmáx)", `${fmt(r.q_max, 3)} m³/s`, true),
    ...dato("Tiempo del máximo (TQmáx)", `${r.t_q_max} min`),
    ...dato("Recibe de", n.anteriores.length ? n.anteriores.join(", ") : "— (cabecera)"),
    ...dato("Área propia / acumulada (Ai / Af)", `${fmt(r.area_propia, 2)} / ${fmt(r.area, 2)} ha`),
    ...dato("Sección", r.hidraulica ? `${seccionTexto(r.hidraulica)}${h.presion ? " · a presión" : ""}` : "—"),
    ...dato("Velocidad (V) / Tirante (h)", r.hidraulica ? `${fmt(h.velocidad, 2)} m/s / ${fmt(h.tirante, 2)} m` : "—"),
    ...dato("Retardo del tramo (TR)", `${r.tr} min${r.origen_tv && r.origen_tv !== "L/V" ? ` (${r.origen_tv})` : ""}`),
  );
  partes.push(dl);
  const av = [...new Set(r.avisos || [])];
  if (av.length) partes.push(el("p", { class: "avisos" }, av.join("; ")));
  ficha.replaceChildren(...partes);
  hidrogramaNodo(graf, r);
}

// ---------------------------------------------------------------- pestañas y acciones
function mostrarTab(t) {
  document.querySelectorAll(".pestanas button").forEach((b) => b.classList.toggle("activa", b.dataset.tab === t));
  document.querySelectorAll(".tab").forEach((s) => s.classList.toggle("activa", s.id === `tab-${t}`));
  const f = $("#filtro");
  f.hidden = !(t === "resultados" || t === "hidrograma");
  if (!f.hidden) $(`#tab-${t}`).prepend(f);
  if (t === "hidrograma") graficoHidrograma();
  if (t === "lluvia") graficoLluvia();
  if (t === "datos") renderPanelDatos();
}

/** Avisos que afectan a toda la obra (p. ej. tramos sin conducto): quedan fijos arriba de las pestañas. */
function renderAvisosObra() {
  const caja = $("#avisos-obra");
  const lista = resultados ? (resultados.avisos_obra || []).filter((a) => a.startsWith("ATENCIÓN")) : [];
  caja.hidden = !lista.length;
  caja.textContent = lista.join("\n");
}

// ---------------------------------------------------------------- importar sistema antiguo
const ARCHIVOS_LEGACY = [
  { nombre: "DATOS", patron: /^(DATOS|DTS)/i, uso: "Longitud y subcuenca (T, A, C) de cada nodo", necesario: true },
  { nombre: "MTR", patron: /^MTR/i, uso: "Conexiones entre nodos (o IZQ con tramos)", necesario: true },
  { nombre: "LLUVIA…", patron: /^LLUVIA/i, uso: "Curvas de lluvia (todas las recurrencias)", necesario: true },
  { nombre: "PRT", patron: /^PRT/i, uso: "Conductos (tipo, n, pendiente, D o B). Sin él el retardo es 0 y el caudal sale mayor", necesario: true },
  { nombre: "D", patron: /^D\d*$/i, uso: "Qué LLUVIA usó la corrida", necesario: false },
  { nombre: "IZQ", patron: /^IZQ/i, uso: "Rótulos: nombre del conducto, nombre de la cuenca y tramo", necesario: false },
  { nombre: "TTL", patron: /^TTL/i, uso: "Nombre de la obra", necesario: false },
];
// Archivos agregados al diálogo (elegidos o arrastrados, en una o varias veces). Clave: nombre en mayúsculas,
// así el mismo archivo agregado dos veces no se duplica.
const archivosLegacy = new Map();
function agregarArchivosLegacy(files) {
  for (const f of files) archivosLegacy.set(f.name.toUpperCase(), f);
  renderListaLegacy();
}
function usoArchivoLegacy(nombre) {
  return ARCHIVOS_LEGACY.find((a) => a.patron.test(nombre));
}
function renderListaLegacy() {
  const nombres = [...archivosLegacy.values()].map((f) => f.name);
  $("#leg-agregados").replaceChildren(...[...archivosLegacy.entries()].map(([clave, f]) => {
    const uso = usoArchivoLegacy(f.name);
    return el("li", { class: uso ? "" : "no-usa" },
      el("span", {}, f.name), uso ? "" : el("span", { class: "nota" }, "no se usa"),
      el("button", { type: "button", title: `Quitar ${f.name}`, onclick: () => { archivosLegacy.delete(clave); renderListaLegacy(); } }, "✕"));
  }));
  $("#btn-leg-limpiar").hidden = !archivosLegacy.size;
  $("#btn-legacy-ok").disabled = !archivosLegacy.size;
  const usaIzq = $("#chk-izq").checked;
  $("#leg-lista").replaceChildren(...ARCHIVOS_LEGACY.map((a) => {
    const hallados = nombres.filter((n) => a.patron.test(n));
    const opcional = !a.necesario || (a.nombre === "MTR" && usaIzq);
    const estado = hallados.length ? `✓ ${hallados.join(", ")}` : opcional ? "—" : "falta";
    return el("tr", { class: hallados.length ? "ok" : opcional ? "" : "falta" },
      el("td", {}, el("b", {}, a.nombre)), el("td", {}, opcional ? "Opcional" : "Necesario"), el("td", {}, a.uso), el("td", {}, estado));
  }));
}

async function calcular({ silencioso = false } = {}) {
  clearTimeout(temporizador);
  if (!obra) return;
  if (!obra.nodos.length) { resultados = null; errorCalculo = null; desactualizado = false; estado(); renderResultados(); renderPanelDatos(); return; }
  if (calculando) { repetir = true; return; }
  calculando = true;
  estado();
  const enviada = version;
  try {
    const r = await postJSON("/api/calcular", obra);
    resultados = await r.json();
    errorCalculo = null;
    desactualizado = version !== enviada;
    $("#btn-resultados").disabled = $("#btn-pdf").disabled = desactualizado;
    fijarFiltro(filtro, null, modoFiltro);
    if (!silencioso) {
      const avisos = resultados.nodos.filter((n) => n.avisos.length).length;
      const obraAv = resultados.avisos_obra || [];
      mensaje(`${resultados.nodos.length} nodos calculados con la lluvia ${resultados.lluvia}` + (avisos ? ` — ${avisos} con avisos (ver columna Avisos en Resultados)` : "") +
        (obraAv.length ? "\n" + obraAv.join("\n") : ""), false);
    }
  } catch (e) {
    errorCalculo = e.message;
    if (!silencioso) mensaje(e.message, true);
  } finally {
    calculando = false;
    estado();
    renderPanelDatos();
    renderAvisosObra();
    if (repetir) { repetir = false; calcular({ silencioso: true }); }
  }
}

function iniciar() {
  renderConstantes();
  document.querySelectorAll(".pestanas button").forEach((b) => b.addEventListener("click", () => mostrarTab(b.dataset.tab)));
  enlazarParametros();
  enlazarFiltro();
  $("#btn-calcular").addEventListener("click", () => calcular({ silencioso: false }));
  // menú Archivo: se cierra al elegir una opción o al hacer clic afuera
  const menu = $("#menu-archivo");
  menu.querySelectorAll("button").forEach((b) => b.addEventListener("click", () => { menu.open = false; }));
  document.addEventListener("click", (e) => { if (menu.open && !menu.contains(e.target)) menu.open = false; });
  $("#btn-nodo-res").addEventListener("click", () => { fijarFiltro(new Set([seleccionado])); mostrarTab("resultados"); });
  $("#btn-nodo-hid").addEventListener("click", () => { fijarFiltro(new Set([seleccionado])); mostrarTab("hidrograma"); });
  $("#btn-inicio").addEventListener("click", () => {
    if (obra && sucio && !confirm("Hay cambios que no se guardaron en Excel. ¿Volver al inicio igual? (la obra queda disponible en «Continuar»)")) return;
    mostrarInicio();
  });
  $("#op-vacia").addEventListener("click", () => cargar(obraVacia(), "Obra nueva: agregá nodos con «+ Agregar nodo»."));
  $("#btn-agregar").addEventListener("click", () => {
    const ult = obra.nodos[obra.nodos.length - 1];
    const id = Math.max(0, ...obra.nodos.map((n) => n.id || 0)) + 1;
    obra.nodos.push({ id, conducto: "", cuenca: "", tramo: "", longitud: ult ? ult.longitud : 100, anteriores: [], isocronas: [],
      v_fija: null, tv_fijo: null,
      seccion: ult ? { ...ult.seccion } : { tipo: "C", nc: 1, n: 0.013, pendiente: 2, diametro: null, base: null, tirante: null, talud: null, presion: false, h1: null } });
    seleccionado = id;
    invalidar(); renderDatos(); renderFiltro(); renderPanelDatos();
    marcarFila(true);
  });
  $("#btn-guardar").addEventListener("click", () => descargar("/api/exportar/obra", obra).then(() => { sucio = false; }).catch((e) => mensaje(e.message, true)));
  $("#btn-resultados").addEventListener("click", () => descargar("/api/exportar/resultados", obra).catch((e) => mensaje(e.message, true)));
  $("#btn-pdf").addEventListener("click", () => descargar("/api/exportar/pdf", obra).catch((e) => mensaje(e.message, true)));
  $("#in-excel").addEventListener("change", async (e) => {
    const f = e.target.files[0]; if (!f) return;
    const fd = new FormData(); fd.append("archivo", f);
    try { cargar(await (await api("/api/importar", { method: "POST", body: fd })).json(), `Planilla "${f.name}" cargada.`); }
    catch (err) { mensaje(err.message, true); }
    e.target.value = "";
  });
  $("#op-legacy").addEventListener("click", () => { renderListaLegacy(); $("#dlg-legacy").showModal(); });
  // elegir: cada selección se suma a lo ya agregado; se vacía el input para poder elegir otro (o el mismo) después
  $("#in-legacy").addEventListener("change", (e) => { agregarArchivosLegacy(e.target.files); e.target.value = ""; });
  $("#btn-leg-elegir").addEventListener("click", () => $("#in-legacy").click());
  $("#btn-leg-limpiar").addEventListener("click", () => { archivosLegacy.clear(); renderListaLegacy(); });
  // arrastrar: sobre el recuadro se agregan; en el resto de la ventana se ignoran (si no, la ventana abriría el archivo)
  const zona = $("#leg-zona");
  zona.addEventListener("click", (e) => { if (!e.target.closest("button")) $("#in-legacy").click(); });
  zona.addEventListener("keydown", (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); $("#in-legacy").click(); } });
  for (const ev of ["dragenter", "dragover"]) zona.addEventListener(ev, (e) => { e.preventDefault(); zona.classList.add("encima"); });
  zona.addEventListener("dragleave", (e) => { if (!zona.contains(e.relatedTarget)) zona.classList.remove("encima"); });
  zona.addEventListener("drop", (e) => {
    e.preventDefault();
    zona.classList.remove("encima");
    if (e.dataTransfer?.files?.length) agregarArchivosLegacy(e.dataTransfer.files);
  });
  for (const ev of ["dragover", "drop"]) window.addEventListener(ev, (e) => { if (!zona.contains(e.target)) e.preventDefault(); });
  $("#chk-izq").addEventListener("change", renderListaLegacy);
  $("#dlg-legacy").addEventListener("close", async () => {
    if ($("#dlg-legacy").returnValue !== "ok") return;
    const files = [...archivosLegacy.values()];
    if (!files.length) return;
    const fd = new FormData();
    for (const f of files) fd.append("archivos", f);
    fd.append("mtr_de_izq", $("#chk-izq").checked ? "1" : "0");
    try {
      const o = await (await api("/api/importar-legacy", { method: "POST", body: fd })).json();
      archivosLegacy.clear();  // si da error, quedan para agregar el que falta y reintentar
      renderListaLegacy();
      cargar(o, `Obra importada (${files.length} archivos, lluvia ${o.lluvia?.seleccion ?? ""}).` + (o.verificacion ? "\n" + o.verificacion : ""));
    }
    catch (err) { mensaje(err.message, true); }
  });
  let espera = null;
  window.addEventListener("resize", () => {
    clearTimeout(espera);
    espera = setTimeout(() => {
      if (!obra) return;
      if ($("#tab-lluvia").classList.contains("activa")) graficoLluvia();
      if ($("#tab-hidrograma").classList.contains("activa")) graficoHidrograma();
      if ($("#tab-datos").classList.contains("activa")) renderNodo();
    }, 150);
  });
  mostrarInicio();
}

iniciar();
