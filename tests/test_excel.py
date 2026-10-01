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


def test_hoja_resultados_con_formato_mur(tmp_path):
    """La hoja Resultados sigue las columnas de la hoja MUR de Libro1 y reproduce sus valores."""
    from tests.test_libro1 import obra as obra_libro1

    obra = obra_libro1(1.0)
    excel.escribir_resultados(obra, hidrograma.calcular(obra), None, tmp_path / "r.xlsx")
    ws = load_workbook(tmp_path / "r.xlsx")["Resultados"]
    encabezado = [c.value for c in ws[4]]
    assert encabezado[:17] == excel.MUR_COLUMNAS
    assert ws["K3"].value == "Secciones"
    mur = {  # Nodo: (T, A, C, Qmáx, TQmáx, Tipo, B, V, H) de la hoja MUR
        1: (8, 0.5, 0.6, 0.10, 8, "c", 0.4, 0.84, 0.34), 3: (7, 1.75, 0.6, 0.24, 15, "c", 0.6, 1.09, 0.43),
        6: (20, 6.25, 0.6, 0.66, 20, "c", 0.9, 1.42, 0.62),
    }
    filas = {r[0]: r for r in ws.iter_rows(min_row=5, values_only=True)}
    for nodo, (t, a, c, q, tq, tipo, b, v, h) in mur.items():
        f = filas[nodo]
        assert (f[2], f[3], f[4]) == (t, pytest.approx(a), c)
        assert (round(f[5], 2), f[6], f[10], f[12]) == (q, tq, tipo, b)
        assert (round(f[15], 2), round(f[16], 2)) == (v, h)


LIBRO1 = Path(__file__).resolve().parents[1] / "Libro1.xlsx"


@pytest.mark.skipif(not LIBRO1.exists(), reason="falta Libro1.xlsx")
def test_abre_libro1_tal_cual():
    """Libro1.xlsx (hojas Datos, N, LLUVIA con título y MUR) se abre y reproduce su hoja Datos."""
    from racional.core import clasico

    obra = excel.leer_obra(LIBRO1)
    assert len(obra.nodos) == 6
    assert obra.nodos[3].anteriores == [1, 2] and obra.nodos[6].anteriores == [4, 5]
    assert obra.nodos[1].v_fija == 0.5 and obra.nodos[1].longitud == 1000
    assert [c.nombre for c in obra.curvas_lluvia] == ["R=2", "R=5", "R=10", "R=25", "R=50"]
    assert obra.lluvia.nombre == "R=2"
    assert obra.nodos[1].seccion.tipo == "C" and obra.nodos[1].seccion.diametro == 0.4  # de la hoja MUR
    res = clasico.calcular(obra)
    assert {i: r.tc for i, r in res.items()} == {1: 8, 2: 15, 3: 48, 4: 81, 5: 15, 6: 114}
    assert [round(r.q, 2) for r in res.values()] == [0.10, 0.14, 0.12, 0.18, 0.14, 0.24]


def test_hoja_lluvia_con_titulo_y_unidades(tmp_path):
    from openpyxl import Workbook

    wb = Workbook()
    ws = wb.active
    ws.title = "Nodos"
    ws.append(["Nodo", "Long. (m)", "Tc (min)", "A (ha)", "C", "Tipo", "N° conductos", "n Manning", "Pendiente (‰)"])
    ws.append([1, 100, 15, 2.0, 0.6, "C", 1, 0.013, 2])
    ws = wb.create_sheet("Lluvia")
    ws.append(["REGIMEN DE LLUVIAS (mm/h)"])
    ws.append([])
    ws.append(["d", "R=2", "R=10"])
    ws.append(["(min)", "(años)", "(años)"])
    for d in range(1, 241):
        ws.append([d, 300 / d**0.5, 450 / d**0.5])
    wb.save(tmp_path / "x.xlsx")
    obra = excel.leer_obra(tmp_path / "x.xlsx")
    assert [c.nombre for c in obra.curvas_lluvia] == ["R=2", "R=10"]
    assert obra.lluvia.duracion_max == 240
