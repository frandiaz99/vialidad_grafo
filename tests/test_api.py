"""API FastAPI: mismos casos que la web más los errores de validación de Pydantic."""

import io
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from openpyxl import load_workbook

from racional.api.main import app

OBRA_A = Path(__file__).resolve().parents[1] / "Método Racional" / "Método Racional" / "RACIONAL"


@pytest.fixture(scope="module")
def cliente():
    return TestClient(app)


@pytest.fixture
def obra(cliente):
    return cliente.get("/api/v1/plantilla").json()


def test_health_y_docs(cliente):
    assert cliente.get("/health").json()["status"] == "ok"
    esquema = cliente.get("/openapi.json").json()
    assert "/api/v1/obras/calcular" in esquema["paths"]
    assert cliente.get("/", follow_redirects=False).headers["location"] == "/docs"


def test_calcular_plantilla(cliente, obra):
    r = cliente.post("/api/v1/obras/calcular", json=obra)
    assert r.status_code == 200, r.text
    res = r.json()
    assert [n["id"] for n in res["nodos"]] == [1, 2, 3, 4, 5, 6]
    nodo1 = res["nodos"][0]
    assert nodo1["q_max"] == pytest.approx(0.09513, abs=1e-5)
    assert nodo1["hidraulica"]["dimension"] == pytest.approx(0.4)  # diámetro comercial
    assert "clasico" in nodo1 and "q" not in nodo1  # el hidrograma solo se pide explícito
    # El caudal no disminuye hacia aguas abajo
    q = {n["id"]: n["q_max"] for n in res["nodos"]}
    assert q[6] >= max(q[4], q[5])


def test_calcular_con_hidrogramas_sin_clasico(cliente, obra):
    res = cliente.post("/api/v1/obras/calcular?hidrogramas=true&comparar_clasico=false", json=obra).json()
    assert len(res["nodos"][0]["q"]) == 240
    assert len(res["intensidad"]) == 240
    assert "clasico" not in res["nodos"][0]


def test_validar(cliente, obra):
    assert cliente.post("/api/v1/obras/validar", json=obra).json()["valida"] is True
    obra["nodos"][2]["anteriores"] = [99]
    v = cliente.post("/api/v1/obras/validar", json=obra).json()
    assert v["valida"] is False and "99" in v["problemas"][0]


def test_red_invalida_da_422(cliente, obra):
    obra["nodos"][0]["anteriores"] = [6]  # ciclo 1 -> 3 -> 4 -> 6 -> 1
    r = cliente.post("/api/v1/obras/calcular", json=obra)
    assert r.status_code == 422
    assert any("ciclo" in p for p in r.json()["detail"])


@pytest.mark.parametrize("cambio", [
    lambda o: o["nodos"][0]["seccion"].update(tipo="X"),  # tipo de conducto inexistente
    lambda o: o["nodos"][0]["seccion"].update(n=-0.013),  # Manning negativo
    lambda o: o.update(nodos=[]),  # obra sin nodos
    lambda o: o["nodos"].append(dict(o["nodos"][0])),  # id repetido
    lambda o: o["lluvia"].update(curvas=[{"nombre": "vacía"}]),  # curva sin fórmula ni tabla
])
def test_entrada_invalida_da_422(cliente, obra, cambio):
    cambio(obra)
    assert cliente.post("/api/v1/obras/calcular", json=obra).status_code == 422


def test_acepta_numeros_como_texto(cliente, obra):
    """Lo que manda una planilla o un formulario: coma decimal y celdas vacías."""
    obra["nodos"][0]["seccion"]["pendiente"] = "2,0"
    obra["nodos"][0]["seccion"]["tipo"] = "c"
    obra["parametros"]["t_inicio"] = ""
    r = cliente.post("/api/v1/obras/calcular", json=obra)
    assert r.status_code == 200, r.text
    assert r.json()["avisos_obra"]  # se informa el valor por defecto de t_inicio


def test_error_del_motor_da_400(cliente, obra):
    obra["nodos"][0]["seccion"].update(pendiente=None, diametro=None)  # circular sin D ni pendiente
    r = cliente.post("/api/v1/obras/calcular", json=obra)
    assert r.status_code == 200  # el nodo se informa con aviso, no corta el cálculo
    assert r.json()["nodos"][0]["avisos"]
    r = cliente.post("/api/v1/hidraulica/dimensionar", json={"q": 1, "seccion": {"tipo": "C"}})
    assert r.status_code == 400 and "pendiente" in r.json()["detail"]


@pytest.mark.parametrize("seccion, incognita, campo, esperado", [
    ({"tipo": "C", "pendiente": 2}, "diámetro", "diametro", 0.9),  # lleva al comercial (paso 0,10 m)
    ({"tipo": "C", "diametro": 0.9}, "pendiente", "pendiente", None),
    ({"tipo": "R", "base": 1.0, "pendiente": 1}, "tirante", "tirante", None),
])
def test_dimensionar(cliente, seccion, incognita, campo, esperado):
    r = cliente.post("/api/v1/hidraulica/dimensionar", json={"q": 0.8, "seccion": seccion})
    assert r.status_code == 200, r.text
    d = r.json()
    assert d["incognita"] == incognita
    assert d["capacidad"] == pytest.approx(0.8, rel=1e-3)  # conduce exactamente el caudal pedido
    if esperado is not None:
        assert d[campo] == pytest.approx(esperado)


def test_exportar_e_importar(cliente, obra):
    r = cliente.post("/api/v1/obras/exportar?formato=resultados", json=obra)
    assert r.status_code == 200
    assert "Resultados" in load_workbook(io.BytesIO(r.content)).sheetnames

    r = cliente.post("/api/v1/obras/exportar?formato=pdf", json=obra)
    assert r.status_code == 200 and r.content[:4] == b"%PDF"

    r = cliente.post("/api/v1/obras/exportar?formato=obra", json=obra)
    r2 = cliente.post("/api/v1/obras/importar", files={"archivo": ("obra.xlsx", r.content, "application/octet-stream")})
    assert r2.status_code == 200, r2.text
    assert r2.json()["nodos"] == obra["nodos"]


def test_importar_archivo_que_no_es_excel(cliente):
    r = cliente.post("/api/v1/obras/importar", files={"archivo": ("x.xlsx", b"no soy un excel", "application/octet-stream")})
    assert r.status_code == 400


@pytest.mark.skipif(not OBRA_A.exists(), reason="faltan los archivos originales")
def test_importar_sistema_viejo_y_calcular(cliente):
    archivos = [("archivos", (n, (OBRA_A / n).read_bytes())) for n in ("DATOS", "LLUVIA02", "IZQ", "TTL", "PRT")]
    r = cliente.post("/api/v1/obras/importar-legacy", files=archivos, data={"mtr_de_izq": "true"})
    assert r.status_code == 200, r.text
    obra = r.json()
    assert len(obra["nodos"]) == 99
    res = cliente.post("/api/v1/obras/calcular", json=obra).json()
    assert res["nodos"][0]["t_q_max"] == 16
