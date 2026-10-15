"""Planillas para imprimir (reemplazan la salida por LPT1 de PLD.EXE y PLR.EXE).

1ª planilla: datos (subcuencas propias).  2ª planilla: resultados.
"""

from __future__ import annotations

import re
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from ..core.modelo import Obra
from ..core.red import aguas_abajo, orden_de_calculo
from .planilla import COLUMNAS_RESULTADOS, ecuacion_lluvia, fila_resultados, texto_pdf, tramo_texto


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


def _ecuacion_pdf(texto: str) -> str:
    """Escapa el texto y pone el exponente como superíndice: "d-0.424" -> d<super>-0.424</super>."""
    texto = escape(texto)
    return re.sub(r"\bd\s*\^?\s*(\()?\s*([-−]\s*\d+(?:[.,]\d+)?)(?(1)\s*\))", r"d<super>\2</super>", texto)


def escribir_pdf(obra: Obra, res_h: dict, path) -> None:
    est = getSampleStyleSheet()
    doc = SimpleDocTemplate(str(path) if not hasattr(path, "write") else path, pagesize=landscape(A4),
                            leftMargin=10 * mm, rightMargin=10 * mm, topMargin=10 * mm, bottomMargin=10 * mm,
                            title=f"Método Racional - {obra.nombre}")
    cab = [
        Paragraph(f"<b>OBRA:</b> {escape(obra.nombre)}", est["Title"]),
        Paragraph("DESAGÜES PLUVIALES - MÉTODO RACIONAL", est["Heading3"]),
        Paragraph(_ecuacion_pdf(ecuacion_lluvia(obra.lluvia)), est["Normal"]),
        Spacer(1, 4 * mm),
    ]
    orden = orden_de_calculo(obra)
    abajo = aguas_abajo(obra)

    # 1ª planilla: datos
    filas = [["Nodo", "Tramo", "Recibe de", "Long. (m)", "Isócronas  T(min) / A(ha) / C"]]
    for nid in orden:
        n = obra.nodos[nid]
        iso = "   ".join(f"{p.t} / {p.area:.2f} / {p.c:.2f}" for p in n.isocronas)
        filas.append([nid, tramo_texto(n, abajo), ", ".join(map(str, n.anteriores)), _f(n.longitud), iso])
    historia = cab + [Paragraph("Planilla de datos", est["Heading4"]),
                      _tabla(filas, [16 * mm, 24 * mm, 30 * mm, 20 * mm, 160 * mm]),
                      PageBreak()] + cab

    # 2ª planilla: resultados (mismas columnas que la hoja Resultados del Excel)
    filas = [[t.replace(" (", "\n(") for t, _, _ in COLUMNAS_RESULTADOS]]
    for nid in orden:
        valores = fila_resultados(obra.nodos[nid], res_h[nid], abajo)
        filas.append([texto_pdf(v, d) for v, (_, _, d) in zip(valores, COLUMNAS_RESULTADOS)])
    historia += [Paragraph("Planilla de resultados", est["Heading4"]),
                 _tabla(filas, [12 * mm, 18 * mm, 13 * mm, 14 * mm, 12 * mm, 17 * mm, 15 * mm, 16 * mm, 15 * mm,
                                14 * mm, 56 * mm, 16 * mm, 16 * mm, 18 * mm])]
    doc.build(historia)
