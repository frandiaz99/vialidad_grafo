import io

import openpyxl

from tormenta.web.app import create_app


def _cliente():
    return create_app().test_client()


def test_calcular_y_excel():
    c = _cliente()
    datos = c.get("/api/ejemplo").get_json()
    r = c.post("/api/calcular", json=datos).get_json()
    assert [t["recurrencia"] for t in r["tormentas"]] == [5, 10, 50]
    assert round(r["tc"]["promedio"], 2) == 2.63
    assert round(max(r["tormentas"][0]["bloques"]), 2) == 21.92

    x = c.post("/api/excel", json=datos)
    assert x.status_code == 200
    wb = openpyxl.load_workbook(io.BytesIO(x.data))
    assert wb.sheetnames == ["TC", "LLUVIA", "Tormenta Diseno"]
    ws = wb["Tormenta Diseno"]
    assert ws["B8"].value == 10 and round(ws["F19"].value, 2) == 21.92  # mismas celdas que la planilla original
    # un solo gráfico de barras agrupadas, una serie roja por recurrencia, como la planilla
    assert len(ws._charts) == 1
    series = ws._charts[0].series
    assert len(series) == 3
    assert [s.graphicalProperties.solidFill.srgbClr for s in series] == ["E6A5A3", "B06260", "7B1E1C"]


def test_arranca_sin_datos_de_ejemplo():
    c = _cliente()
    datos = c.get("/api/inicial").get_json()
    assert all(v is None for k, v in datos["cuenca"].items() if k != "nombre")
    assert datos["recurrencias"] == [] and datos["intervalo_min"] is None and datos["duracion_h"] is None
    assert len(datos["lluvia"]) == 7  # la ecuación de la lluvia sí queda cargada
    r = c.post("/api/excel", json=datos)
    assert r.status_code == 400 and "Área" in r.get_json()["error"]


def test_sin_intervalo_calcula_tc_y_avisa():
    c = _cliente()
    datos = c.get("/api/ejemplo").get_json()
    datos["intervalo_min"] = None
    r = c.post("/api/calcular", json=datos).get_json()
    assert r["tormentas"] == [] and any("intervalo" in a for a in r["avisos"])
    assert round(r["tc"]["promedio"], 2) == 2.63


def test_fila_vacia_de_lluvia_se_ignora_y_error_claro():
    c = _cliente()
    datos = c.get("/api/ejemplo").get_json()
    datos["lluvia"].append({"recurrencia": None, "a": None, "b": None, "c": None})
    assert c.post("/api/calcular", json=datos).status_code == 200
    datos["cuenca"]["cota_superior"] = 10
    r = c.post("/api/calcular", json=datos)
    assert r.status_code == 400 and "cota" in r.get_json()["error"]
