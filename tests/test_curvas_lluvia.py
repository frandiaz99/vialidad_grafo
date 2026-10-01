"""Varias curvas de lluvia por obra (una por recurrencia) y selección de la que se usa."""

from pathlib import Path

import pytest
from openpyxl import Workbook, load_workbook

from racional.core import clasico, hidrograma
from racional.io import excel, json_io, legacy

OBRA_A = Path(__file__).resolve().parents[1] / "Método Racional" / "Método Racional" / "RACIONAL"


def _planilla_con_lluvias(ruta, recurrencia=None):
    wb = Workbook()
    ws = wb.active
    ws.title = "Obra"
    if recurrencia:
        ws.append(["Recurrencia seleccionada (R)", recurrencia])
    ws = wb.create_sheet("Nodos")
    ws.append(["Nodo", "Long. (m)", "Tc (min)", "A (ha)", "C", "Tipo", "N° conductos", "n Manning", "Pendiente (‰)"])
    ws.append([1, 100, 15, 2.0, 0.6, "C", 1, 0.013, 2])
    ws = wb.create_sheet("Lluvia")
    ws.append(["d (min)", "R=2", "R=5", "R=10"])
    for d in range(1, 241):
        ws.append([d, 300 / d**0.5, 400 / d**0.5, 500 / d**0.5])
    wb.save(ruta)


def test_excel_lee_todas_las_curvas_y_selecciona(tmp_path):
    _planilla_con_lluvias(tmp_path / "a.xlsx", "R=10")
    obra = excel.leer_obra(tmp_path / "a.xlsx")
    assert [c.nombre for c in obra.curvas_lluvia] == ["R=2", "R=5", "R=10"]
    assert obra.lluvia.nombre == "R=10"
    # "10" o "R = 10 años" también la encuentran
    _planilla_con_lluvias(tmp_path / "b.xlsx", "R = 10 años")
    assert excel.leer_obra(tmp_path / "b.xlsx").lluvia.nombre == "R=10"
    # ida y vuelta: se conservan las tres y la selección
    excel.escribir_obra(obra, tmp_path / "c.xlsx")
    leida = excel.leer_obra(tmp_path / "c.xlsx")
    assert [c.nombre for c in leida.curvas_lluvia] == ["R=2", "R=5", "R=10"]
    assert leida.lluvia.nombre == "R=10"


def test_excel_sin_recurrencia_usa_la_primera_con_aviso(tmp_path):
    _planilla_con_lluvias(tmp_path / "a.xlsx")
    obra = excel.leer_obra(tmp_path / "a.xlsx")
    assert obra.lluvia.nombre == "R=2"
    assert any("Recurrencia" in a for a in obra.avisos)


def test_recurrencia_inexistente_es_error(tmp_path):
    _planilla_con_lluvias(tmp_path / "a.xlsx", "R=100")
    with pytest.raises(excel.ErrorPlanilla):
        excel.leer_obra(tmp_path / "a.xlsx")


@pytest.mark.skipif(not OBRA_A.exists(), reason="faltan los archivos originales")
def test_sistema_antiguo_trae_las_cuatro_recurrencias():
    obra = legacy.obra_desde_control(OBRA_A / "D", OBRA_A / "S", mtr_de_izq=True)
    assert [c.nombre for c in obra.curvas_lluvia] == ["R=2", "R=5", "R=10", "R=50"]
    assert obra.lluvia.nombre == "R=2"  # la que indica el archivo D
    assert all(c.duracion_max == 240 for c in obra.curvas_lluvia)  # LLUVIA10 traía dos 0.00 de más
    q2 = hidrograma.calcular(obra)[1].q_max
    obra.fijar_curvas(obra.curvas_lluvia, "R=10")
    assert hidrograma.calcular(obra)[1].q_max > q2


def test_json_actual_y_formato_anterior():
    obra = excel.plantilla_ejemplo()
    assert [c.nombre for c in obra.curvas_lluvia] == ["R=2", "R=5", "R=10", "R=25", "R=50"]
    d = json_io.obra_a_dict(obra)
    d["lluvia"]["seleccion"] = "R=25"
    o = json_io.obra_desde_dict(d)
    assert o.lluvia.nombre == "R=25" and len(o.curvas_lluvia) == 5
    # formato anterior (una sola curva, como lo guardaba el navegador)
    d["lluvia"] = {"nombre": "R=2", "coeficientes": [343, -0.481, 12], "valores": []}
    o = json_io.obra_desde_dict(d)
    assert o.lluvia.coeficientes == (343, -0.481, 12)
    assert json_io.resultados_a_dict(o, hidrograma.calcular(o), clasico.calcular(o))["lluvia"] == "R=2"


def test_hojas_de_salida_con_nombres_completos(tmp_path):
    obra = excel.plantilla_ejemplo()
    excel.escribir_resultados(obra, hidrograma.calcular(obra), clasico.calcular(obra), tmp_path / "r.xlsx")
    wb = load_workbook(tmp_path / "r.xlsx")
    res = [c.value for c in wb["Resultados"][4]]
    assert res[:17] == excel.MUR_COLUMNAS and "Área propia (Ai) [ha]" in res
    assert "R=2" in wb["Resultados"]["I1"].value
    cla = [c.value for c in wb["Clásico"][1]]
    assert "Tc propio (Tci) [min]" in cla and "Tc acumulado (Tcf) [min]" in cla and "Área acumulada (Af) [ha]" in cla
    comp = wb["Comparación"]
    assert comp["C2"].value == "Método completo (diseño)"
    assert [c.value for c in comp[3]][-1] == "¿Cambia la sección?"
