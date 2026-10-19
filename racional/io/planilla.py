"""Planilla de resultados común al PDF y al Excel (formato de la planilla del sistema antiguo).

Nodo | Tramo | Tc | A (propia) | C | Qmáx | TQmáx | Long. | Pend. (‰) | n | Sección | Tirante | Veloc. | Sumidero
"""

from __future__ import annotations

import re

from ..core.lluvia import CurvaIDF

# (título, formato de Excel, decimales para el PDF; None = texto o entero tal cual)
COLUMNAS_RESULTADOS = [
    ("Nodo", "0", None),
    ("Tramo", "@", None),
    ("Tc (min)", "0", None),
    ("A (ha)", "0.00", 2),
    ("C", "0.00", 2),
    ("Qmáx (m³/s)", "0.00", 2),
    ("TQmáx (min)", "0", None),
    ("Long. (m)", "0.00", 2),
    ("Pend. (‰)", "0.0", 1),
    ("n", "0.000", 3),
    ("Sección", "@", None),
    ("Tirante (m)", "0.00", 2),
    ("Veloc. (m/s)", "0.00", 2),
    ("Sumidero (l/s)", "0", 0),
]


def _talud(m: float) -> str:
    return f"1:{m:g}"


def seccion_texto(h) -> str:
    """CIRC 1 x D=0.50m · RECT 1 x B=0.80m H=0.60m · TRAP 1 x B=0.50m H=0.50m t=1:1 · — sin conducto."""
    if h is None:
        return "—"
    presion = " (a presión)" if h.presion else ""
    alto = f" H={h.h1:.2f}m" if h.h1 else ""
    if h.tipo == "C":
        return f"CIRC {h.nc} x D={h.diametro:.2f}m{presion}"
    if h.tipo == "R":
        return f"RECT {h.nc} x B={h.base:.2f}m{alto}{presion}"
    return f"TRAP {h.nc} x B={h.base:.2f}m{alto} t={_talud(h.talud)}"


# Tc que se informa en los nodos sin área propia (empalmes): el sistema antiguo les cargaba T = 6 en DATOS
TC_SIN_AREA = 6


def tramo_texto(nodo, abajo: dict[int, int]) -> str:
    """El rótulo cargado; si no hay, se arma con la red: "3-10" (el 3 descarga en el 10). La salida queda vacía."""
    if nodo.tramo:
        return nodo.tramo
    return f"{nodo.id}-{abajo[nodo.id]}" if nodo.id in abajo else ""


def fila_resultados(nodo, r, abajo: dict[int, int] | None = None) -> list:
    """Valores de una fila (números sin redondear; el formato lo pone cada salida).
    ``abajo``: nodo -> nodo al que descarga (red.aguas_abajo), para el tramo cuando no está cargado."""
    h = r.hidraulica
    return [
        nodo.id, tramo_texto(nodo, abajo or {}), nodo.tc_propio or TC_SIN_AREA, nodo.area_propia, nodo.c_propio or None,
        r.q_max, r.t_q_max, nodo.longitud,
        h.pendiente * 1000 if h else None, h.n if h else None, seccion_texto(h),
        h.tirante if h else None, h.velocidad if h else None, r.q_sumidero,
    ]


def texto_pdf(valor, decimales) -> str:
    if valor is None or valor == "":
        return ""
    if decimales is None or isinstance(valor, str):
        return str(valor)
    return f"{valor:.{decimales}f}"


def ecuacion_lluvia(curva: CurvaIDF | None) -> str:
    """Texto del encabezado de las planillas, p. ej. "I = 459.9 x d-0.424 - 25.6 (R = 10 años)"."""
    if curva is None:
        return ""
    texto = curva.ecuacion() or "Lluvia de la tabla de intensidades"
    if not re.search(r"\bR\s*=", texto):
        m = re.search(r"R\s*=\s*(\d+(?:[.,]\d+)?)", curva.nombre or "")
        if m:
            texto += f" (R = {m.group(1)} años)"
        elif curva.nombre:
            texto += f" ({curva.nombre})"
    return texto
