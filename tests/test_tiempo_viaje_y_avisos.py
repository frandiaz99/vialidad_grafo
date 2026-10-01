"""V fija / Tv fijo por tramo, avisos de valores por defecto y constantes informativas."""

from openpyxl import Workbook, load_workbook

from racional.core import clasico, hidrograma
from racional.core.constantes import CONSTANTES
from racional.io import excel, json_io
from racional.web.app import create_app
from tests.test_libro1 import obra as obra_libro1


def test_v_fija_reproduce_hoja_datos_de_libro1():
    """Libro1 usa Vesc = 0,5 m/s y L = 1000 m: TV = 33 min, sin modo constante."""
    o = obra_libro1(1000, "L/V")
    for n in o.nodos.values():
        n.v_fija = 0.5
    res = clasico.calcular(o)
    assert {i: r.tc for i, r in res.items()} == {1: 8, 2: 15, 3: 48, 4: 81, 5: 15, 6: 114}
    assert all(r.tv == 33 and r.origen_tv == "V fija" for r in res.values())
    assert round(res[6].q, 2) == 0.24


def test_prioridad_tv_fijo_v_fija_modo_obra():
    o = obra_libro1(1000, "constante", tv=3)
    o.nodos[1].tv_fijo = 7
    o.nodos[1].v_fija = 0.5  # Tv fijo tiene prioridad
    o.nodos[2].v_fija = 2.0  # 1000 / 2 / 60 = 8,33 -> 8
    res = hidrograma.calcular(o)
    assert (res[1].tr, res[1].origen_tv) == (7, "Tv fijo")
    assert (res[2].tr, res[2].origen_tv) == (8, "V fija")
    assert (res[3].tr, res[3].origen_tv) == (3, "constante")
    o.parametros.modo_tv = "L/V"
    res = hidrograma.calcular(o)
    assert res[3].origen_tv == "L/V"
    assert res[3].tr == int(1000 / res[3].hidraulica.velocidad / 60 + 0.5)


def _planilla(tmp_path, fila_nodo, encabezado, obra_filas=()):
    wb = Workbook()
    ws = wb.active
    ws.title = "Obra"
    for f in obra_filas:
        ws.append(list(f))
    ws = wb.create_sheet("Nodos")
    ws.append(encabezado)
    ws.append(fila_nodo)
    ruta = tmp_path / "x.xlsx"
    wb.save(ruta)
    return ruta


def test_avisos_por_valores_por_defecto(tmp_path):
    ruta = _planilla(tmp_path, [1, 100, 10, 1.0, None, None, None, None, 2],
                     ["Nodo", "Long. (m)", "Tc (min)", "A (ha)", "C", "Tipo", "N° conductos", "n Manning",
                      "Pendiente (‰)"])
    obra = excel.leer_obra(ruta)
    avisos = obra.nodos[1].avisos
    assert "Tipo vacío, se usó C (circular)" in avisos
    assert "N° de conductos vacío, se usó 1" in avisos
    assert "n de Manning vacío, se usó 0,013" in avisos
    assert "C vacío: la subcuenca no aporta caudal" in avisos
    assert any("Tiempo de viaje" in a for a in obra.avisos)
    assert any("sin hoja 'Lluvia'" in a for a in obra.avisos)
    res = hidrograma.calcular(obra)
    assert "n de Manning vacío, se usó 0,013" in res[1].avisos
    assert res[1].q_max == 0  # C vacío -> la subcuenca no aporta


def test_sin_avisos_si_todo_esta_cargado(tmp_path):
    ruta = tmp_path / "p.xlsx"
    excel.escribir_obra(excel.plantilla_ejemplo(), ruta)
    obra = excel.leer_obra(ruta)
    assert obra.avisos == []
    assert all(not n.avisos for n in obra.nodos.values())


def test_columna_vesc_de_libro1_y_ida_y_vuelta(tmp_path):
    ruta = _planilla(tmp_path, [1, 1000, 8, 0.5, 0.6, "C", 1, 0.013, 2, 0.5],
                     ["Nodo", "Long. (m)", "T min", "A ha", "C", "Tipo", "N°", "n Manning", "Pend.", "Vesc.m/s"])
    obra = excel.leer_obra(ruta)
    assert obra.nodos[1].v_fija == 0.5
    obra.nodos[1].tv_fijo = 12
    excel.escribir_obra(obra, tmp_path / "y.xlsx")
    leida = excel.leer_obra(tmp_path / "y.xlsx")
    assert (leida.nodos[1].v_fija, leida.nodos[1].tv_fijo) == (0.5, 12)


def test_bloque_de_constantes_no_afecta_el_calculo(tmp_path):
    ruta = tmp_path / "p.xlsx"
    excel.escribir_obra(excel.plantilla_ejemplo(), ruta)
    wb = load_workbook(ruta)
    ws = wb["Obra"]
    nombres = {c[0] for c in CONSTANTES}
    filas = [r for r in ws.iter_rows() if r[0].value in nombres]
    assert len(filas) == len(CONSTANTES)
    for r in filas:
        r[1].value = 999
    wb.save(ruta)
    q_orig = hidrograma.calcular(excel.plantilla_ejemplo())
    q_mod = hidrograma.calcular(excel.leer_obra(ruta))
    assert all(abs(q_orig[i].q_max - q_mod[i].q_max) < 1e-12 for i in q_orig)


def test_web_campos_nuevos_y_constantes():
    cliente = create_app().test_client()
    assert len(cliente.get("/api/constantes").get_json()) == len(CONSTANTES)
    obra = cliente.get("/api/plantilla").get_json()
    assert obra["avisos_carga"] == []
    obra["nodos"][0]["v_fija"] = 0.5
    obra["nodos"][1]["tv_fijo"] = 4
    obra["nodos"][2]["seccion"]["n"] = None
    obra["parametros"]["t_inicio"] = None
    res = cliente.post("/api/calcular", json=obra).get_json()
    assert res["nodos"][0]["origen_tv"] == "V fija"
    assert res["nodos"][1]["tr"] == 4 and res["nodos"][1]["origen_tv"] == "Tv fijo"
    assert "n de Manning vacío, se usó 0,013" in res["nodos"][2]["avisos"]
    assert any("Tiempo de entrada" in a for a in res["avisos_obra"])
    ida = json_io.obra_a_dict(json_io.obra_desde_dict(obra))
    assert ida["nodos"][0]["v_fija"] == 0.5 and ida["nodos"][1]["tv_fijo"] == 4
