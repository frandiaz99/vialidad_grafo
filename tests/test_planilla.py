"""Planilla de resultados común al PDF y al Excel."""

from pathlib import Path

import pytest
from openpyxl import Workbook, load_workbook

from racional.core import hidrograma
from racional.core.hidraulica import SeccionSpec, dimensionar
from racional.core.lluvia import CurvaIDF
from racional.io import excel, json_io, legacy
from racional.io.planilla import ecuacion_lluvia, fila_resultados, seccion_texto
from racional.io.pdf import _ecuacion_pdf, escribir_pdf

MB = Path(__file__).resolve().parents[1] / "b10" / "b10"


def test_seccion_trapecial_con_talud():
    q = 0.2
    h = dimensionar(q, SeccionSpec("T", 1, 0.025, pendiente=0.0076, base=0.5, talud=1.0, h1=0.5))
    assert seccion_texto(h) == "TRAP 1 x B=0.50m H=0.50m t=1:1"
    h = dimensionar(q, SeccionSpec("T", 2, 0.025, pendiente=0.0076, base=0.5, talud=1.5))
    assert seccion_texto(h) == "TRAP 2 x B=0.50m t=1:1.5"
    h = dimensionar(q, SeccionSpec("C", 1, 0.013, pendiente=0.002))
    assert seccion_texto(h).startswith("CIRC 1 x D=") and seccion_texto(h).endswith("m")
    assert seccion_texto(None) == "—"


def test_ecuacion_de_la_lluvia():
    f = CurvaIDF.desde_formula(459.9, -0.424, 25.6, nombre="R=10")
    assert ecuacion_lluvia(f) == "I = 459.9 x d-0.424 - 25.6 (R = 10 años)"
    t = CurvaIDF.desde_tabla([100.0] * 240, nombre="R=10")
    assert ecuacion_lluvia(t) == "Lluvia de la tabla de intensidades (R = 10 años)"
    t.formula = "I = 459.9 x d-0.424 - 25.6"
    assert ecuacion_lluvia(t) == "I = 459.9 x d-0.424 - 25.6 (R = 10 años)"
    t.formula = "I = 459.9 x d-0.424 - 25.6 (R = 10 años)"  # no se repite la recurrencia
    assert ecuacion_lluvia(t) == t.formula
    assert _ecuacion_pdf("I = 459.9 x d-0.424 - 25.6") == "I = 459.9 x d<super>-0.424</super> - 25.6"


def test_texto_de_la_ecuacion_ida_y_vuelta(tmp_path):
    obra = excel.plantilla_ejemplo()
    r10 = next(c for c in obra.curvas_lluvia if c.nombre == "R=10")
    r10.formula = "I = 459.9 x d-0.424 - 25.6"
    obra.fijar_curvas(obra.curvas_lluvia, "R=10")
    excel.escribir_obra(obra, tmp_path / "o.xlsx")
    leida = excel.leer_obra(tmp_path / "o.xlsx")
    assert leida.lluvia.nombre == "R=10" and leida.lluvia.formula == "I = 459.9 x d-0.424 - 25.6"
    d = json_io.obra_a_dict(leida)
    assert json_io.obra_desde_dict(d).lluvia.formula == "I = 459.9 x d-0.424 - 25.6"


def test_excel_anterior_con_texto_en_la_hoja_obra(tmp_path):
    wb = Workbook()
    ws = wb.active
    ws.title = "Obra"
    ws.append(["Parámetro", "Valor"])
    ws.append(["Recurrencia seleccionada (R)", "R=10"])
    ws.append(["Fórmula de la lluvia (texto)", "I = 459.9 x d-0.424 - 25.6"])
    ws = wb.create_sheet("Nodos")
    ws.append(["Nodo", "Long. (m)", "Tc (min)", "A (ha)", "C", "Tipo (C/R/T)", "N° conductos", "n Manning", "Pendiente (‰)"])
    ws.append([1, 100, 10, 1.0, 0.5, "C", 1, 0.013, 2])
    ws = wb.create_sheet("Lluvia")
    ws.append(["d (min)", "R=2", "R=10"])
    for d in range(1, 241):
        ws.append([d, 300 / d**0.5, 450 / d**0.5])
    wb.save(tmp_path / "x.xlsx")
    obra = excel.leer_obra(tmp_path / "x.xlsx")
    assert ecuacion_lluvia(obra.lluvia) == "I = 459.9 x d-0.424 - 25.6 (R = 10 años)"


@pytest.mark.skipif(not MB.exists(), reason="faltan los archivos de la obra MB")
def test_planilla_mb(tmp_path):
    obra = legacy.obra_desde_control(MB / "D")
    obra.lluvia.formula = "I = 459.9 x d-0.424 - 25.6"
    res = hidrograma.calcular(obra)
    from racional.core.red import aguas_abajo

    abajo = aguas_abajo(obra)  # MB no tiene IZQ: el tramo sale de la red, como en la planilla vieja
    assert [fila_resultados(obra.nodos[i], res[i], abajo)[1] for i in (1, 3, 99, 100)] == ["1-3", "3-10", "99-100", ""]
    f = fila_resultados(obra.nodos[1], res[1])
    assert (f[0], f[2], round(f[3], 2), round(f[4], 2), round(f[5], 2), f[6], f[7]) == (1, 8, 0.66, 0.6, 0.20, 8, 106)
    assert (round(f[8], 1), round(f[9], 3), f[10]) == (7.6, 0.025, "TRAP 1 x B=0.50m H=0.50m t=1:1")
    assert (round(f[11], 2), round(f[12], 2), round(f[13])) == (0.26, 1.02, 197)
    # nodos sin área propia (empalmes): Tc = 6, como la planilla vieja
    assert [fila_resultados(obra.nodos[i], res[i])[2] for i in (9, 14, 100)] == [6, 6, 6]
    excel.escribir_resultados(obra, res, tmp_path / "r.xlsx")
    assert load_workbook(tmp_path / "r.xlsx")["Resultados"]["A2"].value == "I = 459.9 x d-0.424 - 25.6 (R = 10 años)"
    escribir_pdf(obra, res, tmp_path / "r.pdf")
    assert (tmp_path / "r.pdf").read_bytes()[:4] == b"%PDF"


def test_formula_deducida_de_la_tabla():
    """Las tablas de lluvia se generaron con una fórmula I = a·d^b − c: se recupera para el encabezado."""
    import json

    from racional.core.lluvia import formula_de_tabla

    libro1 = json.loads((Path(__file__).resolve().parents[1] / "racional" / "data" / "lluvia_libro1.json")
                        .read_text(encoding="utf-8"))["curvas"]
    assert formula_de_tabla(libro1["R=10"]) == (459.9, -0.424, 25.6)
    tabla = CurvaIDF.desde_tabla(libro1["R=10"], nombre="R=10")
    assert ecuacion_lluvia(tabla) == "I = 459.9 x d-0.424 - 25.6 (R = 10 años)"
    assert formula_de_tabla([100.0] * 240) is None  # una tabla que no es de esa forma no inventa fórmula


@pytest.mark.skipif(not MB.exists(), reason="faltan los archivos de la obra MB")
def test_formula_de_las_tablas_del_sistema_antiguo():
    assert ecuacion_lluvia(legacy.obra_desde_control(MB / "D").lluvia) == "I = 649.41 x d-0.619 (R = 10 años)"
    ll02 = CurvaIDF.desde_tabla(legacy.leer_lluvia(MB / "LLUVIA02"), nombre="R=2")
    assert ecuacion_lluvia(ll02) == "I = 343 x d-0.481 - 12 (R = 2 años)"


def test_excel_anterior_con_tv_constante_avisa(tmp_path):
    wb = Workbook()
    ws = wb.active
    ws.title = "Obra"
    ws.append(["Parámetro", "Valor"])
    ws.append(["Tiempo de viaje (L/V o constante)", "constante"])
    ws.append(["Tv constante (min)", 3])
    ws = wb.create_sheet("Nodos")
    ws.append(["Nodo", "Long. (m)", "Tc (min)", "A (ha)", "C", "Tipo (C/R/T)", "N° conductos", "n Manning", "Pendiente (‰)"])
    ws.append([1, 100, 10, 1.0, 0.5, "C", 1, 0.013, 2])
    wb.save(tmp_path / "x.xlsx")
    obra = excel.leer_obra(tmp_path / "x.xlsx")
    assert any("Tv constante' ya no existe" in a for a in obra.avisos)
    assert hidrograma.calcular(obra)[1].origen_tv == "L/V"


def test_tablas_y_formula_elegida_en_pantalla_ida_y_vuelta(tmp_path):
    """Obra con tablas (R=2, R=10) a la que se le agrega en pantalla la fórmula de Capital Federal R=10:
    las tablas se conservan y la fórmula queda seleccionada al guardar y reabrir el Excel."""
    obra = excel.plantilla_ejemplo()
    tablas = [CurvaIDF.desde_tabla(c.valores, nombre=n) for c, n in zip(obra.curvas_lluvia[:2], ("R=2", "R=10"))]
    formula = CurvaIDF.desde_formula(459.9, -0.424, 25.6, nombre="Fórmula R=10")
    obra.fijar_curvas(tablas + [formula], "Fórmula R=10")
    q_formula = hidrograma.calcular(obra)[6].q_max

    excel.escribir_obra(obra, tmp_path / "o.xlsx")
    leida = excel.leer_obra(tmp_path / "o.xlsx")
    assert [c.nombre for c in leida.curvas_lluvia] == ["R=2", "R=10", "Fórmula R=10"]
    assert leida.lluvia.nombre == "Fórmula R=10" and leida.lluvia.coeficientes == (459.9, -0.424, 25.6)
    assert ecuacion_lluvia(leida.lluvia) == "I = 459.9 x d-0.424 - 25.6 (R = 10 años)"
    assert hidrograma.calcular(leida)[6].q_max == pytest.approx(q_formula)

    d = json_io.obra_a_dict(leida)
    assert json_io.obra_desde_dict(d).lluvia.nombre == "Fórmula R=10"
    d["lluvia"]["seleccion"] = "R=10"  # volver a la tabla
    assert json_io.obra_desde_dict(d).lluvia.coeficientes is None


def test_coeficientes_de_la_tabla_para_la_pantalla():
    """La pantalla muestra en gris los a, b, c que reproducen la tabla seleccionada."""
    obra = excel.plantilla_ejemplo()
    curvas = {c["nombre"]: c for c in json_io.obra_a_dict(obra)["lluvia"]["curvas"]}
    assert curvas["R=10"]["coef_auto"] == [459.9, -0.424, 25.6]
    assert curvas["R=2"]["coef_auto"] is None  # es una fórmula: sus a, b, c ya están en "coeficientes"
    if MB.exists():
        d = json_io.obra_a_dict(legacy.obra_desde_control(MB / "D"))
        assert next(c for c in d["lluvia"]["curvas"] if c["nombre"] == "R=10")["coef_auto"] == [649.41, -0.619, 0.0]
