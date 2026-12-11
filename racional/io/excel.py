"""Entrada y salida en Excel (.xlsx).

Planilla de entrada (una obra):

  Obra         parámetros clave / valor (nombre, modo de Tv, lluvia, etc.)
  Nodos        una fila por nodo: rótulos, longitud, subcuenca simple (T inicio,
               Tc, A, C) y datos del conducto. Celda vacía = incógnita.
  Conexiones   Nodo | Recibe | Recibe | ...   (cualquier cantidad de anteriores)
  Isocronas    (opcional) Nodo | T | A | C, varias filas por nodo; reemplaza a
               T inicio / Tc / A / C de la hoja Nodos para ese nodo.
  Lluvia       (opcional) d (min) | R=2 | R=5 | ...; si falta se usa la fórmula
               de la hoja Obra.
"""

from __future__ import annotations

import unicodedata
import zipfile
from pathlib import Path

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from ..core.constantes import CONSTANTES
from ..core.hidraulica import SeccionSpec
from ..core.lluvia import CurvaIDF
from ..core.modelo import MODO_TV_CONSTANTE, MODO_TV_LV, Isocrona, Nodo, Obra, Parametros, buscar_curva


class ErrorPlanilla(ValueError):
    pass


def _norm(s) -> str:
    s = "" if s is None else str(s)
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
    return "".join(ch for ch in s.lower() if ch.isalnum())


# Columnas de la hoja Nodos: clave interna -> (encabezado, alias normalizados)
COLUMNAS_NODOS = [
    ("nodo", "Nodo", []),
    ("conducto", "Conducto", []),
    ("cuenca", "Cuenca", []),
    ("tramo", "Tramo", []),
    ("longitud", "Long. (m)", ["long", "longitud", "longm", "l"]),
    ("t_inicio", "T inicio (min)", ["tinicio", "tentrada", "t0"]),
    ("tc", "Tc (min)", ["tc", "tmin", "t"]),
    ("area", "A (ha)", ["a", "aha", "area"]),
    ("c", "C", ["c"]),
    ("tipo", "Tipo (C/R/T)", ["tipo"]),
    ("nc", "N° conductos", ["nconductos", "nc", "n0", "cantidad"]),
    ("n", "n Manning", ["nmanning", "manning"]),
    ("pendiente", "Pendiente (‰)", ["pendiente", "pend", "pendx1000"]),
    ("diametro", "D (m)", ["d", "dm", "diametro"]),
    ("base", "B (m)", ["b", "bm", "base"]),
    ("tirante", "Tirante (m)", ["tirante", "hm", "h"]),
    ("talud", "Talud m", ["talud", "m", "taludm"]),
    ("h1", "H1 (m)", ["h1", "h1m"]),
    ("presion", "A presión (S/N)", ["apresion", "presion", "apresionsn"]),
    ("v_fija", "V fija (m/s)", ["vfija", "vfijams", "vesc", "vescms"]),
    ("tv_fijo", "Tv fijo (min)", ["tvfijo", "tvfijomin"]),
]

# Parámetros de obra que, si faltan, generan un aviso (clave -> texto del valor usado)
_AVISAR_OBRA = {
    "modo_tv": "L/V (velocidad del conducto)",
    "duracion_lluvia": "240 min",
    "t_inicio": "5 min",
    "diametro_min": "0 (sin diámetro mínimo)",
    "paso_comercial": "0,10 m",
}

PARAMETROS_OBRA = [
    ("nombre", "Nombre de la obra", ""),
    ("modo_tv", "Tiempo de viaje (L/V o constante)", MODO_TV_LV),
    ("tv_constante", "Tv constante (min)", 3),
    ("duracion_lluvia", "Duración máxima de lluvia (min)", 240),
    ("t_inicio", "Tiempo de entrada por defecto (min)", 5),
    ("diametro_min", "Diámetro mínimo (m)", 0.0),
    ("paso_comercial", "Paso de diámetros comerciales (m)", 0.10),
    ("recurrencia", "Recurrencia seleccionada (R)", ""),
    ("lluvia_nombre", "Fórmula lluvia: nombre / recurrencia", "Fórmula"),
    ("lluvia_a", "Fórmula lluvia a  (I = a·d^b − c)", 343),
    ("lluvia_b", "Fórmula lluvia b", -0.481),
    ("lluvia_c", "Fórmula lluvia c", 12),
]


def _num(v, defecto=None):
    if v is None or (isinstance(v, str) and not v.strip()):
        return defecto
    if isinstance(v, str):
        v = v.strip().replace(",", ".")
    try:
        return float(v)
    except (TypeError, ValueError):
        raise ErrorPlanilla(f"Valor numérico inválido: {v!r}")


def _hoja(wb, nombre):
    for ws in wb.worksheets:
        if _norm(ws.title) == _norm(nombre):
            return ws
    return None


def _filas(ws):
    """Encabezados normalizados y filas no vacías."""
    filas = [list(r) for r in ws.iter_rows(values_only=True)]
    for k, r in enumerate(filas):  # primera fila con algún texto = encabezado
        if any(isinstance(x, str) and x.strip() for x in r):
            return [_norm(x) for x in r], [f for f in filas[k + 1 :] if any(x not in (None, "") for x in f)]
    return [], []


# ---------------------------------------------------------------------------
# Lectura
# ---------------------------------------------------------------------------


def leer_obra(path) -> Obra:
    try:
        wb = load_workbook(path, data_only=True)
    except (zipfile.BadZipFile, KeyError, OSError) as e:  # no es un .xlsx o está dañado
        raise ErrorPlanilla("El archivo no es una planilla .xlsx válida") from e
    if es_formato_libro1(wb):
        return _leer_libro1(wb)
    p = {k: d for k, _, d in PARAMETROS_OBRA}
    cargados: set[str] = set()
    titulos = {k: t for k, t, _ in PARAMETROS_OBRA}
    ws = _hoja(wb, "Obra")
    if ws is not None:
        claves = {_norm(t): k for k, t, _ in PARAMETROS_OBRA}
        claves.update({_norm(k): k for k, _, _ in PARAMETROS_OBRA})
        for fila in ws.iter_rows(values_only=True):
            if fila and _norm(fila[0]) in claves and len(fila) > 1 and fila[1] not in (None, ""):
                p[claves[_norm(fila[0])]] = fila[1]
                cargados.add(claves[_norm(fila[0])])

    modo = MODO_TV_CONSTANTE if _norm(p["modo_tv"]).startswith("const") else MODO_TV_LV
    par = Parametros(duracion_lluvia=int(_num(p["duracion_lluvia"], 240)), modo_tv=modo,
                     tv_constante=int(_num(p["tv_constante"], 3)), t_inicio=int(_num(p["t_inicio"], 5)))
    obra = Obra(nombre=str(p["nombre"] or ""), parametros=par)
    avisos = obra.avisos
    for clave, usado in _AVISAR_OBRA.items():
        if clave not in cargados:
            avisos.append(f"Obra: '{titulos[clave]}' vacío, se usó {usado}")
    if modo == MODO_TV_CONSTANTE and "tv_constante" not in cargados:
        avisos.append(f"Obra: '{titulos['tv_constante']}' vacío, se usó 3 min")
    curvas = _leer_lluvia(wb, p, par.duracion_lluvia, cargados)
    if _hoja(wb, "Lluvia") is None:
        faltan = [titulos[k] for k in ("lluvia_a", "lluvia_b", "lluvia_c") if k not in cargados]
        if faltan:
            avisos.append(f"Obra: sin hoja 'Lluvia' y sin {', '.join(repr(f) for f in faltan)}; "
                          f"se usó la curva {curvas[0].formula}")
    seleccion = p.get("recurrencia") if "recurrencia" in cargados else None
    if seleccion and buscar_curva(curvas, seleccion) is None:
        raise ErrorPlanilla(f"No hay una curva de lluvia para la recurrencia {seleccion!r}. "
                            f"Disponibles: {', '.join(c.nombre for c in curvas)}")
    obra.fijar_curvas(curvas, seleccion)
    if not seleccion and len(curvas) > 1:
        avisos.append(f"Obra: 'Recurrencia seleccionada (R)' vacía, se usó {obra.lluvia.nombre}")

    ws = _hoja(wb, "Nodos")
    if ws is None:
        raise ErrorPlanilla("Falta la hoja 'Nodos'. La planilla debe tener las hojas Obra, Nodos y Conexiones "
                            "(o, con el formato de Libro1, las hojas Datos, N y LLUVIA)")
    enc, filas = _filas(ws)
    idx = {}
    for clave, titulo, alias in COLUMNAS_NODOS:
        for nombre in [_norm(titulo), _norm(clave)] + alias:
            if nombre in enc:
                idx[clave] = enc.index(nombre)
                break
    if "nodo" not in idx:
        raise ErrorPlanilla("La hoja 'Nodos' no tiene la columna 'Nodo'")

    def val(fila, clave):
        k = idx.get(clave)
        return fila[k] if k is not None and k < len(fila) else None

    for num_fila, fila in enumerate(filas, start=2):
        try:
            nid = int(_num(val(fila, "nodo")))
        except (ErrorPlanilla, TypeError):
            raise ErrorPlanilla(f"Nodos, fila {num_fila}: número de nodo inválido")
        try:
            nodo = _nodo_desde_fila(nid, lambda c: val(fila, c), par, p)
        except ErrorPlanilla as e:
            raise ErrorPlanilla(f"Nodos, nodo {nid}: {e}")
        if nid in obra.nodos:
            raise ErrorPlanilla(f"El nodo {nid} está repetido en la hoja 'Nodos'")
        obra.agregar(nodo)

    _leer_conexiones(wb, obra)
    _leer_isocronas(wb, obra)
    return obra


def _nodo_desde_fila(nid, val, par: Parametros, p) -> Nodo:
    avisos = []
    tipo = str(val("tipo") or "").strip().upper()[:1]
    if not tipo:
        tipo = "C"
        avisos.append("Tipo vacío, se usó C (circular)")
    nc, n = _num(val("nc")), _num(val("n"))
    if nc is None:
        nc = 1
        avisos.append("N° de conductos vacío, se usó 1")
    if n is None:
        n = 0.013
        avisos.append("n de Manning vacío, se usó 0,013")
    presion = _norm(val("presion")) in ("s", "si", "true", "1", "x")
    pend = _num(val("pendiente"))
    seccion = SeccionSpec(
        tipo=tipo,
        nc=int(nc),
        n=n,
        pendiente=pend / 1000 if pend else None,
        diametro=_num(val("diametro")) or None,
        base=_num(val("base")) or None,
        tirante=_num(val("tirante")) or None,
        talud=_num(val("talud")),
        presion=presion,
        diametro_min=_num(p["diametro_min"], 0.0),
        paso_comercial=_num(p["paso_comercial"], 0.1),
        h1=_num(val("h1")),
    )
    if seccion.tipo == "T" and seccion.talud == 0:
        seccion.talud = None
    iso = []
    tc, area, c = _num(val("tc")), _num(val("area")), _num(val("c"))
    if tc is not None or area is not None:
        t0 = int(_num(val("t_inicio"), par.t_inicio))
        tc = int(tc if tc is not None else t0 + 1)
        if c is None:
            c = 0.0
            if area:
                avisos.append("C vacío: la subcuenca no aporta caudal")
        if tc <= t0:
            iso = [Isocrona(tc, area or 0.0, c)]
        else:
            iso = [Isocrona(t0, 0.0, c), Isocrona(tc, area or 0.0, c)]
    tv_fijo = _num(val("tv_fijo"))
    return Nodo(id=nid, longitud=_num(val("longitud"), 0.0), isocronas=iso, seccion=seccion,
                conducto=str(val("conducto") or ""), cuenca=str(val("cuenca") or ""),
                tramo=str(val("tramo") or ""), v_fija=_num(val("v_fija")) or None,
                tv_fijo=int(round(tv_fijo)) if tv_fijo is not None else None, avisos=avisos)


def _leer_conexiones(wb, obra: Obra):
    ws = _hoja(wb, "Conexiones")
    if ws is None:
        return
    _, filas = _filas(ws)
    for fila in filas:
        if fila[0] in (None, ""):
            continue
        nid = int(_num(fila[0]))
        if nid not in obra.nodos:
            raise ErrorPlanilla(f"Conexiones: el nodo {nid} no está en la hoja 'Nodos'")
        ant = []
        for x in fila[1:]:
            if x in (None, "", 0):
                continue
            for parte in str(x).replace(";", ",").split(","):  # admite "1, 2" en una celda
                if parte.strip():
                    ant.append(int(_num(parte)))
        obra.nodos[nid].anteriores = ant


def _leer_isocronas(wb, obra: Obra):
    ws = _hoja(wb, "Isocronas")
    if ws is None:
        return
    _, filas = _filas(ws)
    nuevas: dict[int, list[Isocrona]] = {}
    for fila in filas:
        if fila[0] in (None, ""):
            continue
        nid = int(_num(fila[0]))
        if nid not in obra.nodos:
            raise ErrorPlanilla(f"Isocronas: el nodo {nid} no está en la hoja 'Nodos'")
        nuevas.setdefault(nid, []).append(Isocrona(int(_num(fila[1])), _num(fila[2], 0.0), _num(fila[3], 0.0)))
    for nid, iso in nuevas.items():
        obra.nodos[nid].isocronas = sorted(iso, key=lambda x: x.t)


def _leer_lluvia(wb, p, dllv, cargados) -> list[CurvaIDF]:
    """Todas las curvas: una por columna de la hoja Lluvia, más la fórmula de la hoja Obra
    (si se cargó, o si no hay hoja Lluvia)."""
    curvas: list[CurvaIDF] = []
    ws = _hoja(wb, "Lluvia")
    if ws is not None:
        curvas = _curvas_de_tabla(ws)
    if ws is None or {"lluvia_a", "lluvia_b"} <= cargados:
        a, b, c = _num(p["lluvia_a"]), _num(p["lluvia_b"]), _num(p["lluvia_c"], 0.0)
        if a is None or b is None:
            raise ErrorPlanilla("No hay hoja 'Lluvia' ni fórmula de lluvia en la hoja 'Obra'")
        curvas.append(CurvaIDF.desde_formula(a, b, c, duracion_max=dllv,
                                             nombre=str(p.get("lluvia_nombre") or "Fórmula").strip()))
    if not curvas:
        raise ErrorPlanilla("La hoja 'Lluvia' no tiene columnas de intensidad: se espera una columna 'd (min)' con "
                            "1, 2, 3… y a su derecha una columna por recurrencia (R=2, R=5, …) con su nombre en la "
                            "fila de encabezado")
    return curvas


def _curvas_de_tabla(ws) -> list[CurvaIDF]:
    """Lee una tabla de lluvia aunque tenga filas de título o de unidades antes de los datos
    (como la hoja LLUVIA de Libro1): los datos empiezan en la primera fila con una duración numérica
    en la columna A y el encabezado es la fila de arriba cuya columna A dice "d" (o la inmediata anterior)."""
    filas = [list(r) for r in ws.iter_rows(values_only=True)]
    inicio = next((i for i, f in enumerate(filas) if f and isinstance(f[0], (int, float))), None)
    if inicio is None:
        return []
    cab = next((filas[i] for i in range(inicio - 1, -1, -1)
                if filas[i] and _norm(filas[i][0]).startswith("d")), filas[inicio - 1] if inicio else [])
    datos = [f for f in filas[inicio:] if f and isinstance(f[0], (int, float))]
    curvas = []
    for k in range(1, len(cab)):
        if cab[k] in (None, "") or not any(k < len(f) and isinstance(f[k], (int, float)) for f in datos):
            continue
        serie = sorted((int(f[0]), float(f[k])) for f in datos if k < len(f) and isinstance(f[k], (int, float)))
        if not (serie and serie[0][0] == 1 and all(b[0] - a[0] == 1 for a, b in zip(serie, serie[1:]))):
            raise ErrorPlanilla(f"Hoja 'Lluvia', columna {cab[k]!r}: las duraciones deben ser 1, 2, 3, ... "
                                "minutos sin saltos")
        curvas.append(CurvaIDF.desde_tabla([i for _, i in serie], nombre=str(cab[k]).strip()))
    return curvas


# ---------------------------------------------------------------------------
# Planillas con el formato de Libro1.xlsx (hojas Datos, N, LLUVIA y MUR)
# ---------------------------------------------------------------------------


def es_formato_libro1(wb) -> bool:
    return _hoja(wb, "Nodos") is None and _hoja(wb, "Datos") is not None and _hoja(wb, "N") is not None


def _leer_libro1(wb) -> Obra:
    """Convierte una planilla como Libro1.xlsx:

    Datos  Nodo | Tramo | T min (Tc) | A ha | C | Long. m | Vesc. m/s (-> V fija) | ... | R(años)
           (TV, Tf, Af, I y Q son cálculos de la planilla y no se leen)
    N      Nodo | Recibe | Recibe | ...
    LLUVIA d | R=2 | R=5 | ... (con filas de título y unidades)
    MUR    resultados con el formato del sistema antiguo: de ahí se toman los conductos
           (Tipo, N°, B o D, H1, talud, pendiente x1000, n); si no está, quedan con valores por defecto.
    """
    par = Parametros()
    obra = Obra(nombre="Obra (formato Libro1)", parametros=par)
    avisos = obra.avisos
    avisos.append("Planilla con formato Libro1 convertida: hoja Datos como Nodos, N como Conexiones y LLUVIA como curvas de lluvia"
                  " (se usaron los parámetros de obra por defecto: tiempo de viaje L/V con la Vesc de cada tramo, "
                  "tiempo de entrada 5 min, duración 240 min)")

    # --- Datos
    ws = _hoja(wb, "Datos")
    enc, filas = _filas(ws)

    def col(*nombres):
        for n in nombres:
            for k, e in enumerate(enc):
                if e == n or e.startswith(n):
                    return k
        return None

    k_nodo, k_tramo, k_t, k_a = col("nodo"), col("tramo"), col("tmin", "t"), col("aha", "a")
    k_c, k_l, k_v, k_r = col("c"), col("longm", "long"), col("vescms", "vesc"), col("raños", "ranos", "r")
    if k_nodo is None or k_a is None or k_t is None:
        raise ErrorPlanilla("Hoja 'Datos' (formato Libro1): faltan las columnas Nodo, T o A")
    recurrencia = None
    for f in filas:
        if not isinstance(f[k_nodo], (int, float)):
            continue
        val = lambda k: f[k] if k is not None and k < len(f) else None  # noqa: E731
        nid = int(f[k_nodo])
        tc, area, c = _num(val(k_t)), _num(val(k_a), 0.0), _num(val(k_c))
        nodo_avisos = []
        if c is None:
            c = 0.0
            if area:
                nodo_avisos.append("C vacío: la subcuenca no aporta caudal")
        iso = [Isocrona(par.t_inicio, 0.0, c), Isocrona(int(tc), area, c)] if tc and tc > par.t_inicio else (
            [Isocrona(int(tc), area, c)] if tc else [])
        obra.agregar(Nodo(id=nid, longitud=_num(val(k_l), 0.0), isocronas=iso, tramo=str(val(k_tramo) or ""),
                          v_fija=_num(val(k_v)) or None, avisos=nodo_avisos))
        if recurrencia is None and val(k_r) not in (None, ""):
            recurrencia = f"R={_num(val(k_r)):g}"

    # --- N (conexiones)
    _, filas_n = _filas(_hoja(wb, "N"))
    for f in filas_n:
        if f and isinstance(f[0], (int, float)) and int(f[0]) in obra.nodos:
            obra.nodos[int(f[0])].anteriores = [int(x) for x in f[1:] if isinstance(x, (int, float)) and x]

    # --- MUR (conductos ya elegidos)
    ws = _hoja(wb, "MUR")
    con_mur = set()
    if ws is not None:
        for f in ws.iter_rows(min_row=1, values_only=True):
            if not (f and isinstance(f[0], (int, float)) and int(f[0]) in obra.nodos and len(f) > 14):
                continue
            tipo = str(f[10] or "").strip().upper()[:1]
            if tipo not in ("C", "R", "T"):
                continue
            pend, n, nc, dim, h1, talud = (_num(f[8]), _num(f[9]), _num(f[11]), _num(f[12]), _num(f[13]), _num(f[14]))
            sec = SeccionSpec(tipo=tipo, nc=int(nc or 1), n=n or 0.013, pendiente=pend / 1000 if pend else None,
                              h1=h1 or None)
            if tipo == "C":
                sec.diametro = dim or None
            else:
                sec.base = dim or None
                sec.talud = (talud or None) if tipo == "T" else None
            obra.nodos[int(f[0])].seccion = sec
            con_mur.add(int(f[0]))
    for nid, nodo in obra.nodos.items():
        if nid not in con_mur:
            nodo.avisos.append("Sin datos de conducto en la planilla (Libro1 no los trae en 'Datos' y no están en "
                               "'MUR'): cargá tipo, pendiente o diámetro en la pestaña Datos")
    titulo = ws["A1"].value if ws is not None else None
    if isinstance(titulo, str) and titulo.strip():
        obra.nombre = titulo.replace("RESULTADOS", "").strip(" -").strip() or obra.nombre

    # --- lluvia
    ws = _hoja(wb, "Lluvia")
    curvas = _curvas_de_tabla(ws) if ws is not None else []
    if not curvas:
        curvas = [CurvaIDF.desde_formula(343, -0.481, 12, nombre="R=2")]
        avisos.append("Sin hoja LLUVIA: se usó la curva I = 343 · d^-0,481 − 12 (R=2)")
    sel = recurrencia if recurrencia and buscar_curva(curvas, recurrencia) else None
    obra.fijar_curvas(curvas, sel)
    return obra


# ---------------------------------------------------------------------------
# Escritura
# ---------------------------------------------------------------------------

_TITULO = Font(bold=True, color="FFFFFF")
_RELLENO = PatternFill("solid", fgColor="1F4E78")
_BORDE = Border(bottom=Side(style="thin", color="999999"))


def _encabezado(ws, titulos, fila=1):
    for k, t in enumerate(titulos, start=1):
        c = ws.cell(row=fila, column=k, value=t)
        c.font, c.fill, c.border = _TITULO, _RELLENO, _BORDE
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        ws.column_dimensions[get_column_letter(k)].width = max(10, min(28, len(str(t)) + 3))
    ws.row_dimensions[fila].height = 32
    ws.freeze_panes = f"B{fila + 1}"


def _es_simple(nodo: Nodo) -> bool:
    """Subcuenca que se puede cargar como T inicio / Tc / A / C en la hoja Nodos."""
    i = nodo.isocronas
    return len(i) == 2 and i[0].area == 0 and i[0].c == i[1].c and i[0].t < i[1].t


def escribir_obra(obra: Obra, path) -> None:
    """Planilla de entrada (sirve de plantilla y para migrar obras viejas)."""
    wb = Workbook()
    ws = wb.active
    ws.title = "Obra"
    par = obra.parametros
    seccion0 = next(iter(obra.nodos.values())).seccion if obra.nodos else SeccionSpec()
    valores = {
        "nombre": obra.nombre, "modo_tv": par.modo_tv, "tv_constante": par.tv_constante,
        "duracion_lluvia": par.duracion_lluvia, "t_inicio": par.t_inicio,
        "diametro_min": seccion0.diametro_min, "paso_comercial": seccion0.paso_comercial,
        "recurrencia": obra.lluvia.nombre if obra.lluvia else "", "lluvia_nombre": None,
        "lluvia_a": None, "lluvia_b": None, "lluvia_c": None,
    }
    curvas = obra.curvas_lluvia or ([obra.lluvia] if obra.lluvia else [])
    formula = next((c for c in curvas if c.coeficientes), None)
    tablas = [c for c in curvas if not c.coeficientes]
    if formula:
        a, b, c = formula.coeficientes
        valores.update(lluvia_nombre=formula.nombre, lluvia_a=a, lluvia_b=b, lluvia_c=c)
    _encabezado(ws, ["Parámetro", "Valor"])
    ws.column_dimensions["A"].width = 44
    ws.column_dimensions["B"].width = 30
    for clave, titulo, _ in PARAMETROS_OBRA:
        ws.append([titulo, valores.get(clave)])
    ws.append([])
    ws.append(["Fórmula de la lluvia (texto)", obra.lluvia.formula if obra.lluvia else ""])
    ws.append([])
    gris = Font(color="808080", italic=True)
    ws.append(["Constantes del cálculo (solo informativas: no se leen, no modificar)"])
    ws.cell(row=ws.max_row, column=1).font = Font(bold=True, color="808080")
    ws.append(["Constante", "Valor", "Unidad", "Origen"])
    for nombre, valor, unidad, origen in CONSTANTES:
        ws.append([nombre, valor, unidad, origen])
        for col in range(1, 5):
            ws.cell(row=ws.max_row, column=col).font = gris
    ws.column_dimensions["D"].width = 80

    ws = wb.create_sheet("Nodos")
    _encabezado(ws, [t for _, t, _ in COLUMNAS_NODOS])
    complejos = []
    for nodo in obra.nodos.values():
        s = nodo.seccion
        if _es_simple(nodo) and nodo.isocronas:
            t0, t1 = nodo.isocronas
            simple = [t0.t, t1.t, t1.area, t1.c]
        else:
            simple = [None] * 4
            if nodo.isocronas:
                complejos.append(nodo)
        ws.append([
            nodo.id, nodo.conducto, nodo.cuenca, nodo.tramo, nodo.longitud, *simple,
            s.tipo, s.nc, s.n,
            round(s.pendiente * 1000, 6) if s.pendiente else None,
            s.diametro or None, s.base or None, s.tirante or None, s.talud if s.talud else None,
            s.h1 or None, "S" if s.presion else None, nodo.v_fija, nodo.tv_fijo,
        ])

    ws = wb.create_sheet("Conexiones")
    maxa = max([len(n.anteriores) for n in obra.nodos.values()] + [3])
    _encabezado(ws, ["Nodo"] + ["Recibe"] * maxa)
    for nodo in obra.nodos.values():
        ws.append([nodo.id] + nodo.anteriores)

    if complejos:
        ws = wb.create_sheet("Isocronas")
        _encabezado(ws, ["Nodo", "T (min)", "A (ha)", "C"])
        for nodo in complejos:
            for p in nodo.isocronas:
                ws.append([nodo.id, p.t, p.area, p.c])

    if tablas:
        ws = wb.create_sheet("Lluvia")
        _encabezado(ws, ["d (min)"] + [c.nombre or "I (mm/h)" for c in tablas])
        for d in range(1, max(c.duracion_max for c in tablas) + 1):
            ws.append([d] + [round(float(c.valores[d - 1]), 4) if d <= c.duracion_max else None for c in tablas])
    wb.save(path)


# Columnas de la hoja MUR de Libro1.xlsx (T = Tc propio, A = área acumulada, B = base o diámetro,
# H(m) = altura del conducto H1, H m = tirante)
MUR_COLUMNAS = ["Nodo", "Tramo", "T  min", "A   ha", "C", "Qmáx.  m³/s", "TQmáx.  min", "Long.  m", "Pend. (x1000)",
                "n Manning", "Tipo", "N°", "B(m)", "H(m)", "talud", "V m/s", "H   m"]


def _seccion_texto(h) -> str:
    if h is None:
        return ""
    dim = f"D {h.dimension:.2f}" if h.tipo == "C" else f"B {h.dimension:.2f}"
    return f"{h.tipo}{' x' + str(h.nc) if h.nc > 1 else ''} {dim}"


def escribir_resultados(obra: Obra, res_h: dict, res_c: dict | None, path) -> None:
    from ..core.red import orden_de_calculo

    wb = Workbook()
    ws = wb.active
    ws.title = "Resultados"
    # Formato de la hoja MUR de Libro1 (el de la planilla PLR del sistema antiguo), columnas A..Q;
    # a la derecha, columnas adicionales del sistema nuevo.
    par = obra.parametros
    ws["A1"] = f"RESULTADOS - {obra.nombre}"
    ws["A1"].font = Font(bold=True, size=13)
    ws["I1"] = f"Lluvia {obra.lluvia.nombre}" + (f": {obra.lluvia.formula}" if obra.lluvia.formula else "")
    ws["A2"] = ("Método completo (variable en el tiempo).  Tiempo de viaje: " + par.modo_tv
                + (f" = {par.tv_constante} min" if par.modo_tv == MODO_TV_CONSTANTE else ""))
    if obra.avisos:
        ws["I2"] = "Avisos: " + "; ".join(obra.avisos)
        ws["I2"].font = Font(color="B3261E")
    titulos = MUR_COLUMNAS + ["Área propia (Ai) [ha]", "Conducto", "Cuenca", "Recibe de", "Q sumidero (l/s)",
                              "Retardo (min)", "Origen del retardo", "A presión", "Avisos"]
    _encabezado(ws, titulos, fila=4)
    for texto, desde, hasta in (("Secciones", 11, 15), ("Adicionales (sistema nuevo)", 18, len(titulos))):
        ws.merge_cells(start_row=3, start_column=desde, end_row=3, end_column=hasta)
        c = ws.cell(row=3, column=desde, value=texto)
        c.font, c.fill, c.alignment = _TITULO, _RELLENO, Alignment(horizontal="center")
    orden = orden_de_calculo(obra)
    for nid in orden:
        nodo, r = obra.nodos[nid], res_h[nid]
        h = r.hidraulica
        ws.append([
            nid, nodo.tramo, nodo.tc_propio or None, round(r.area_acumulada, 4), nodo.c_propio or None,
            round(r.q_max, 4), r.t_q_max, nodo.longitud,
            round(h.pendiente * 1000, 4) if h else None, h.n if h else None,
            h.tipo.lower() if h else None, h.nc if h else None, round(h.dimension, 3) if h else None,
            h.h1 if h else None, round(h.talud, 3) if h and h.tipo == "T" else None,
            round(h.velocidad, 3) if h else None, round(h.tirante, 3) if h else None,
            round(nodo.area_propia, 4), nodo.conducto, nodo.cuenca, ", ".join(map(str, nodo.anteriores)),
            round(r.q_sumidero, 2), r.tr, r.origen_tv, ("SÍ" if h.presion else "") if h else None,
            "; ".join(r.avisos),
        ])
    ws.column_dimensions[get_column_letter(len(titulos))].width = 50

    if res_c is not None:
        ws = wb.create_sheet("Clásico")
        _encabezado(ws, ["Nodo", "Tramo", "Área propia (Ai) [ha]", "Área acumulada (Af) [ha]",
                         "Coef. de escorrentía equivalente (Ceq)", "Tc propio (Tci) [min]", "Tc acumulado (Tcf) [min]",
                         "Intensidad (I) [mm/h]", "Caudal (Q) [m³/s]", "Tipo", "Diámetro o base (D / B) [m]",
                         "Tirante (h) [m]", "Velocidad (V) [m/s]", "Tiempo de viaje (Tv) [min]", "Origen del Tv", "Avisos"])
        for nid in orden:
            nodo, r = obra.nodos[nid], res_c[nid]
            h = r.hidraulica
            ws.append([nid, nodo.tramo, round(nodo.area_propia, 4), round(r.area, 4), round(r.c_equivalente, 4),
                       nodo.tc_propio or None, r.tc, round(r.intensidad, 2), round(r.q, 4), h.tipo if h else None,
                       round(h.dimension, 3) if h else None, round(h.tirante, 3) if h else None,
                       round(h.velocidad, 3) if h else None, r.tv, r.origen_tv, "; ".join(r.avisos)])
        ws = wb.create_sheet("Comparación")
        ws["A1"] = ("Método completo = resultado de diseño; método simplificado = referencia. "
                    "Diferencia de caudal = cuánto más da el completo que el simplificado. "
                    "'Sí' en la última columna: con el simplificado el conducto quedaría distinto.")
        titulos = ["Nodo", "Tramo", "Caudal máximo (Qmáx) [m³/s]", "Tiempo del máximo (TQmáx) [min]", "Sección",
                   "Caudal (Q) [m³/s]", "Tc acumulado (Tcf) [min]", "Sección",
                   "Diferencia de caudal [%]", "¿Cambia la sección?"]
        _encabezado(ws, titulos, fila=3)
        for texto, desde, hasta in (("Método completo (diseño)", 3, 5), ("Método simplificado (referencia)", 6, 8),
                                    ("Diferencia", 9, 10)):
            ws.merge_cells(start_row=2, start_column=desde, end_row=2, end_column=hasta)
            c = ws.cell(row=2, column=desde, value=texto)
            c.font, c.fill, c.alignment = _TITULO, _RELLENO, Alignment(horizontal="center")
        for nid in orden:
            rh, rc = res_h[nid], res_c[nid]
            sc, ss = _seccion_texto(rh.hidraulica), _seccion_texto(rc.hidraulica)
            ws.append([nid, obra.nodos[nid].tramo, round(rh.q_max, 4), rh.t_q_max, sc, round(rc.q, 4), rc.tc, ss,
                       round((rh.q_max - rc.q) / rc.q * 100, 1) if rc.q else None, "Sí" if sc != ss else "No"])

    ws = wb.create_sheet("Hidrogramas")
    _encabezado(ws, ["t (min)", "I (mm/h)"] + [f"Q nodo {nid} (m³/s)" for nid in orden])
    dllv = obra.parametros.duracion_lluvia
    for t in range(dllv):
        ws.append([t + 1, round(float(obra.lluvia.valores[t]), 3)] + [round(float(res_h[nid].q[t]), 5) for nid in orden])
    wb.save(path)


def plantilla_ejemplo() -> Obra:
    """Ejemplo de Libro1.xlsx (6 nodos) para usar de plantilla."""
    tc_a = {1: (8, 0.5), 2: (15, 1.0), 3: (7, 0.25), 4: (25, 2.0), 5: (15, 1.0), 6: (20, 1.5)}
    ant = {1: [], 2: [], 3: [1, 2], 4: [3], 5: [], 6: [4, 5]}
    tramo = {1: "1-3", 2: "2-3", 3: "3-4", 4: "4-6", 5: "5-6", 6: "6-desc."}
    import json

    obra = Obra(nombre="Ejemplo (Libro1)")
    # Las curvas de la hoja LLUVIA de Libro1: R=2 como fórmula, el resto como tabla
    datos = json.loads((Path(__file__).resolve().parents[1] / "data" / "lluvia_libro1.json").read_text(encoding="utf-8"))
    curvas = [CurvaIDF.desde_formula(343, -0.481, 12, nombre="R=2")]
    curvas += [CurvaIDF.desde_tabla(v, nombre=k) for k, v in datos["curvas"].items() if k != "R=2"]
    obra.fijar_curvas(curvas, "R=2")
    for i, (tc, a) in tc_a.items():
        obra.agregar(Nodo(i, 100.0, [Isocrona(5, 0.0, 0.6), Isocrona(tc, a, 0.6)], ant[i],
                          SeccionSpec("C", 1, 0.013, pendiente=0.002), tramo=tramo[i]))
    return obra
