from pathlib import Path

import pytest
from openpyxl import load_workbook

from racional.core import clasico, hidrograma
from racional.io import excel, legacy

OBRA_A = Path(__file__).resolve().parents[1] / "Método Racional" / "Método Racional" / "RACIONAL"


def _iguales(a, b):
    ra, rb = hidrograma.calcular(a), hidrograma.calcular(b)
    assert list(ra) == list(rb)
    for nid in ra:
        assert ra[nid].q_max == pytest.approx(rb[nid].q_max, rel=1e-9)
        assert ra[nid].t_q_max == rb[nid].t_q_max
        assert ra[nid].tr == rb[nid].tr
        assert ra[nid].hidraulica.dimension == pytest.approx(rb[nid].hidraulica.dimension)


def test_plantilla_ida_y_vuelta(tmp_path):
    obra = excel.plantilla_ejemplo()
    excel.escribir_obra(obra, tmp_path / "p.xlsx")
    leida = excel.leer_obra(tmp_path / "p.xlsx")
    assert leida.lluvia.coeficientes == (343, -0.481, 12)
    _iguales(obra, leida)


@pytest.mark.skipif(not OBRA_A.exists(), reason="faltan los archivos originales")
def test_migracion_obra_a_ida_y_vuelta(tmp_path):
    obra = legacy.obra_desde_control(OBRA_A / "D", OBRA_A / "S", mtr_de_izq=True)
    excel.escribir_obra(obra, tmp_path / "obra_a.xlsx")
    leida = excel.leer_obra(tmp_path / "obra_a.xlsx")
    assert leida.nombre == "Urbanizacion OBRA_A"
    assert leida.nodos[8].anteriores == [3, 7]
    _iguales(obra, leida)


def test_resultados(tmp_path):
    obra = excel.plantilla_ejemplo()
    excel.escribir_resultados(obra, hidrograma.calcular(obra), clasico.calcular(obra), tmp_path / "r.xlsx")
    wb = load_workbook(tmp_path / "r.xlsx")
    assert wb.sheetnames == ["Resultados", "Clásico", "Comparación", "Hidrogramas"]
    assert wb["Hidrogramas"].max_row == 241


def test_planilla_con_conexiones_en_una_celda_e_isocronas(tmp_path):
    from openpyxl import Workbook

    wb = Workbook()
    ws = wb.active
    ws.title = "Nodos"
    ws.append(["Nodo", "Long. (m)", "Tc (min)", "A (ha)", "C", "Tipo", "n Manning", "Pendiente (‰)"])
    ws.append([1, 100, 10, 1.0, 0.5, "C", 0.013, 2])
    ws.append([2, 100, 10, 1.0, 0.5, "C", 0.013, 2])
    ws.append([3, 100, None, None, None, "C", 0.013, 2])
    ws2 = wb.create_sheet("Conexiones")
    ws2.append(["Nodo", "Recibe"])
    ws2.append([3, "1, 2"])
    ws3 = wb.create_sheet("Isocronas")
    ws3.append(["Nodo", "T", "A", "C"])
    ws3.append([3, 5, 0, 0.7])
    ws3.append([3, 8, 0.3, 0.7])
    ws3.append([3, 12, 0.5, 0.7])
    wb.save(tmp_path / "x.xlsx")
    obra = excel.leer_obra(tmp_path / "x.xlsx")
    assert obra.nodos[3].anteriores == [1, 2]
    assert [p.t for p in obra.nodos[3].isocronas] == [5, 8, 12]
    assert obra.nodos[1].isocronas[0].t == 5  # tiempo de entrada por defecto
    res = hidrograma.calcular(obra)
    assert res[3].q_max >= res[1].q_max
