"""Planillas para imprimir (reemplazan la salida por LPT1 de PLD.EXE y PLR.EXE).

1ª planilla: datos (subcuencas propias).  2ª planilla: resultados.
"""

from __future__ import annotations

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from ..core.modelo import MODO_TV_CONSTANTE, Obra
from ..core.red import orden_de_calculo


def _f(v, d=2):
    return "" if v is None else f"{v:.{d}f}"


def _tabla(filas, anchos):
    t = Table(filas, colWidths=anchos, repeatRows=1)
    t.setStyle(TableStyle([
        ("FONT", (0, 0), (-1, -1), "Helvetica", 7.5),
        ("FONT", (0, 0), (-1, 0), "Helvetica-Bold", 7.5),
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1F4E78")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#999999")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F2F5F9")]),
    ]))
    return t


def escribir_pdf(obra: Obra, res_h: dict, path) -> None:
    est = getSampleStyleSheet()
    doc = SimpleDocTemplate(str(path) if not hasattr(path, "write") else path, pagesize=landscape(A4),
                            leftMargin=10 * mm, rightMargin=10 * mm, topMargin=10 * mm, bottomMargin=10 * mm,
                            title=f"Método Racional - {obra.nombre}")
    par = obra.parametros
    tv = f"constante = {par.tv_constante} min" if par.modo_tv == MODO_TV_CONSTANTE else "L / V"
    cab = [
        Paragraph(f"<b>OBRA:</b> {obra.nombre}", est["Title"]),
        Paragraph("DESAGÜES PLUVIALES - MÉTODO RACIONAL", est["Heading3"]),
        Paragraph(f"Lluvia {obra.lluvia.nombre}{': ' + obra.lluvia.formula if obra.lluvia.formula else ''}. &nbsp; Tiempo de viaje: {tv}. "
                  f"&nbsp; Duración máxima analizada: {par.duracion_lluvia} min.", est["Normal"]),
        Spacer(1, 4 * mm),
    ]
    orden = orden_de_calculo(obra)

    # 1ª planilla: datos
    filas = [["Nodo", "Nombre del\nconducto", "Nombre de\nla cuenca", "Tramo", "Recibe de", "Long. (m)", "Isócronas  T(min) / A(ha) / C"]]
    for nid in orden:
        n = obra.nodos[nid]
        iso = "   ".join(f"{p.t} / {p.area:.2f} / {p.c:.2f}" for p in n.isocronas)
        filas.append([nid, n.conducto, n.cuenca, n.tramo, ", ".join(map(str, n.anteriores)), _f(n.longitud), iso])
    historia = cab + [Paragraph("Planilla de datos", est["Heading4"]),
                      _tabla(filas, [14 * mm, 30 * mm, 18 * mm, 20 * mm, 24 * mm, 18 * mm, 150 * mm]),
                      PageBreak()] + cab

    # 2ª planilla: resultados
    filas = [["Nodo", "Nombre del\nconducto", "Nombre de\nla cuenca", "Tramo", "Qmáx\nm³/s", "T Qmáx\nmin", "Long.\nm", "Pend.\n‰", "n",
              "Sección", "Tirante\nm", "Veloc.\nm/s", "Sumidero\nl/s", "Retardo\nmin"]]
    for nid in orden:
        n, r = obra.nodos[nid], res_h[nid]
        h = r.hidraulica
        if h is None:
            sec = "—"
        elif h.tipo == "C":
            sec = f"CIRC {h.nc} × D={h.diametro:.2f}" + (" (a presión)" if h.presion else "")
        elif h.tipo == "R":
            sec = f"RECT {h.nc} × B={h.base:.2f}" + (f" H={h.h1:.2f}" if h.h1 else "") + (" (a presión)" if h.presion else "")
        else:
            sec = f"TRAP {h.nc} × B={h.base:.2f} m={h.talud:.2f}" + (f" H={h.h1:.2f}" if h.h1 else "")
        filas.append([nid, n.conducto, n.cuenca, n.tramo, _f(r.q_max), r.t_q_max, _f(n.longitud),
                      _f(h.pendiente * 1000, 3) if h else "", _f(h.n, 4) if h else "", sec,
                      _f(h.tirante) if h else "", _f(h.velocidad) if h else "", _f(r.q_sumidero, 0), r.tr])
    historia += [Paragraph("Planilla de resultados", est["Heading4"]),
                 _tabla(filas, [12 * mm, 28 * mm, 16 * mm, 18 * mm, 16 * mm, 15 * mm, 16 * mm, 15 * mm, 14 * mm,
                                52 * mm, 16 * mm, 16 * mm, 18 * mm, 16 * mm])]
    doc.build(historia)
