import io
from pathlib import Path

import pytest
from openpyxl import load_workbook

from racional.web.app import create_app

OBRA_A = Path(__file__).resolve().parents[1] / "Método Racional" / "Método Racional" / "RACIONAL"


@pytest.fixture
def cliente():
    return create_app().test_client()


def test_pagina(cliente):
    r = cliente.get("/")
    assert r.status_code == 200
    assert "Método Racional" in r.get_data(as_text=True)


def test_plantilla_calcular_y_exportar(cliente):
    obra = cliente.get("/api/plantilla").get_json()
    assert len(obra["nodos"]) == 6
    res = cliente.post("/api/calcular", json=obra).get_json()
    assert [n["id"] for n in res["nodos"]] == [1, 2, 3, 4, 5, 6]
    assert len(res["nodos"][0]["q"]) == 240
    assert "clasico" not in res["nodos"][0]

    r = cliente.post("/api/exportar/resultados", json=obra)
    assert r.status_code == 200
    assert "Resultados" in load_workbook(io.BytesIO(r.data)).sheetnames

    r = cliente.post("/api/exportar/pdf", json=obra)
    assert r.status_code == 200 and r.data[:4] == b"%PDF"

    r = cliente.post("/api/exportar/obra", json=obra)
    r2 = cliente.post("/api/importar", data={"archivo": (io.BytesIO(r.data), "obra.xlsx")},
                      content_type="multipart/form-data")
    assert r2.get_json()["nodos"] == obra["nodos"]


def test_errores_legibles(cliente):
    obra = cliente.get("/api/plantilla").get_json()
    obra["nodos"][2]["anteriores"] = [99]
    r = cliente.post("/api/calcular", json=obra)
    assert r.status_code == 400
    assert "99" in r.get_json()["error"]

    obra = cliente.get("/api/plantilla").get_json()
    obra["nodos"][0]["seccion"]["pendiente"] = None  # circular sin D ni pendiente
    res = cliente.post("/api/calcular", json=obra).get_json()
    assert res["nodos"][0]["avisos"]


@pytest.mark.skipif(not OBRA_A.exists(), reason="faltan los archivos originales")
def test_importar_sistema_viejo(cliente):
    archivos = [(open(OBRA_A / n, "rb"), n) for n in ("DATOS", "LLUVIA02", "IZQ", "TTL", "PRT")]
    r = cliente.post("/api/importar-legacy", data={"archivos": archivos, "mtr_de_izq": "1"},
                     content_type="multipart/form-data")
    for f, _ in archivos:
        f.close()
    obra = r.get_json()
    assert r.status_code == 200, obra
    assert obra["nombre"] == "Urbanizacion OBRA_A"
    assert len(obra["nodos"]) == 99
    res = cliente.post("/api/calcular", json=obra).get_json()
    assert res["nodos"][0]["t_q_max"] == 16
