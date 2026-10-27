"""Planilla de resultados con el formato de "TCpara Fran.xlsx" (hojas TC, LLUVIA y Tormenta Diseno)."""

from __future__ import annotations

from openpyxl import Workbook
from openpyxl.chart import BarChart, Reference, Series
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from ..core.modelo import Calculo, Resultado

_DATO = PatternFill("solid", fgColor="FFFF00")  # amarillo: datos ingresados
_CAB = PatternFill("solid", fgColor="FABF8F")
_NEGRITA = Font(bold=True)
_CENTRO = Alignment(horizontal="center", vertical="center", wrap_text=True)


def _cabecera(ws, fila, col, textos):
    for k, t in enumerate(textos):
        celda = ws.cell(fila, col + k, t)
        celda.fill, celda.font, celda.alignment = _CAB, _NEGRITA, _CENTRO


def _hoja_tc(ws, c: Calculo, r: Resultado):
    cu = c.cuenca
    ws["A2"], ws["A2"].font = "DATOS de la CUENCA", _NEGRITA
    _cabecera(ws, 4, 1, ["Cuenca", "Area (ha)", "Area (km2)", "LC (m)", "LC (km)", "Cota Superior (m)",
                         "Cota Descarga (m)", "H (m)", "Pend.Long. (m/m)"])
    fila = [cu.nombre, cu.area_ha, cu.area_km2, cu.lc_m, cu.lc_km, cu.cota_superior, cu.cota_descarga,
            cu.desnivel, cu.pendiente]
    for k, v in enumerate(fila):
        ws.cell(5, 1 + k, v)
    for col in (2, 4, 6, 7):
        ws.cell(5, col).fill = _DATO
    _cabecera(ws, 4, 11, ["Cuenca", *r.tc.metodos, "Tiempo Concent. (hs)", "Duración Tormenta Diseño (hs)"])
    for k, v in enumerate([cu.nombre, *r.tc.metodos.values(), r.tc.promedio, r.duracion_h]):
        ws.cell(5, 11 + k, v)
    ws.cell(5, 17).fill = _DATO
    for col in range(1, 18):
        ws.column_dimensions[get_column_letter(col)].width = 12
    ws.row_dimensions[4].height = 45
    for fila_ in ws.iter_rows(min_row=5, max_row=5):
        for celda in fila_:
            if isinstance(celda.value, float):
                celda.number_format = "0.0000" if celda.column == 9 else "0.00"


def _hoja_lluvia(ws, c: Calculo):
    ws["B1"], ws["B1"].font = "ECUACIÓN de la LLUVIA", _NEGRITA
    ws["B3"] = "I = A /(d + B)^C"
    _cabecera(ws, 5, 2, ["Recurrencia (años)", "A", "B", "C"])
    for k, p in enumerate(c.lluvia):
        for j, v in enumerate((p.recurrencia, p.a, p.b, p.c)):
            ws.cell(6 + k, 2 + j, v)
    fin = 6 + len(c.lluvia) + 2
    ws.cell(fin, 2, "donde:")
    for k, t in enumerate(["I = intensidad de la lluvia en milímetros/hora", "d = duración de las lluvias en minutos",
                           "A, B, C = Parámetros de ajuste"]):
        ws.cell(fin + 1 + k, 3, t)
    ws.column_dimensions["B"].width = 14


def _hoja_tormenta(ws, r: Resultado):
    fila_cab = 6
    for k, t in enumerate(r.tormentas):
        col = 2 + 6 * k  # bloques en B, H, N, … como en la planilla
        for j, (nombre, valor) in enumerate((("A = ", t.parametros.a), ("B = ", t.parametros.b), ("C = ", t.parametros.c))):
            ws.cell(2 + j, col, nombre)
            ws.cell(2 + j, col + 1, valor)
        ws.cell(2, col + 3, f"R={t.recurrencia:g} años").font = _NEGRITA
        _cabecera(ws, fila_cab, col, ["Dur. (min)", "Inten. (mm/h)", "Precipitación", "", ""])
        ws.merge_cells(start_row=fila_cab, start_column=col + 2, end_row=fila_cab, end_column=col + 4)
        _cabecera(ws, fila_cab + 1, col, ["", "", "Acum. (mm)", "Parcial (mm)", "Dist. Bloques Alter. (mm)"])
        for j in range(2):
            ws.merge_cells(start_row=fila_cab, start_column=col + j, end_row=fila_cab + 1, end_column=col + j)
        filas = list(zip(t.duracion, t.intensidad, t.acumulada, t.parcial, t.bloques))
        for i, valores in enumerate(filas):
            for j, v in enumerate(valores):
                celda = ws.cell(fila_cab + 2 + i, col + j, v)
                celda.number_format = "0" if j == 0 else "0.00"
        for j in range(5):
            ws.column_dimensions[get_column_letter(col + j)].width = 12
    ws.row_dimensions[fila_cab + 1].height = 45
    if r.tormentas:
        _grafico(ws, r, fila_cab)


def colores_rojos(n: int) -> list[str]:
    """Tonos de rojo de claro (R menor) a oscuro (R mayor), como el estilo 4 de Excel (rojo C0504D del tema)."""
    claro, oscuro = (0xE6, 0xA5, 0xA3), (0x7B, 0x1E, 0x1C)
    if n == 1:
        return ["C0504D"]
    return ["".join(f"{round(a + (b - a) * k / (n - 1)):02X}" for a, b in zip(claro, oscuro)) for k in range(n)]


def _grafico(ws, r: Resultado, fila_cab: int):
    """Un solo gráfico de barras agrupadas, una serie por recurrencia, al costado de las tablas."""
    primera = fila_cab + 2
    ultima = fila_cab + 1 + len(r.tormentas[0].duracion)
    grafico = BarChart()
    grafico.type, grafico.grouping = "col", "clustered"
    rs = [f"{t.recurrencia:g}" for t in r.tormentas]
    lista = rs[0] if len(rs) == 1 else ", ".join(rs[:-1]) + " y " + rs[-1]
    grafico.title = f"Precipitación de {r.duracion_h:g} horas de Duración (R={lista} años)"
    grafico.y_axis.title = "Precipitación (mm)"
    grafico.x_axis.title = "Duración (min)"
    grafico.y_axis.number_format = "0"
    grafico.x_axis.delete = grafico.y_axis.delete = False
    grafico.gapWidth = 42
    grafico.legend.position = "b"
    for k, (t, color) in enumerate(zip(r.tormentas, colores_rojos(len(r.tormentas)))):
        col = 2 + 6 * k
        serie = Series(Reference(ws, min_col=col + 4, min_row=primera, max_row=ultima), title=f"R={t.recurrencia:g} años")
        serie.graphicalProperties.solidFill = color
        serie.graphicalProperties.line.noFill = True
        grafico.series.append(serie)
    grafico.set_categories(Reference(ws, min_col=2, min_row=primera, max_row=ultima))
    grafico.width, grafico.height = 24, 12
    ws.add_chart(grafico, f"{get_column_letter(2 + 6 * len(r.tormentas))}{fila_cab}")


def escribir(c: Calculo, r: Resultado, destino) -> None:
    wb = Workbook()
    _hoja_tc(wb.active, c, r)
    wb.active.title = "TC"
    _hoja_lluvia(wb.create_sheet("LLUVIA"), c)
    _hoja_tormenta(wb.create_sheet("Tormenta Diseno"), r)
    if r.avisos:
        wb["Tormenta Diseno"]["B1"] = "Aviso: " + "; ".join(r.avisos)
        wb["Tormenta Diseno"]["B1"].font = Font(bold=True, color="B3261E")
    wb.save(destino)
