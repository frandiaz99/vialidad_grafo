"""Reproduce los valores de "TCpara Fran.xlsx" (la planilla de Fabián)."""

from pathlib import Path

import openpyxl
import pytest

from tormenta.core import modelo

PLANILLA = Path(__file__).resolve().parents[1] / "TCpara Fran.xlsx"
pytestmark = pytest.mark.skipif(not PLANILLA.exists(), reason="falta TCpara Fran.xlsx")


@pytest.fixture(scope="module")
def libro():
    return openpyxl.load_workbook(PLANILLA, data_only=True)


@pytest.fixture(scope="module")
def resultado():
    return modelo.calcular(modelo.ejemplo())


def test_tiempo_de_concentracion(libro, resultado):
    ws = libro["TC"]
    for col, metodo in zip("LMNO", ("California", "Temez", "Snyder", "Kirpich")):
        assert resultado.tc.metodos[metodo] == pytest.approx(ws[f"{col}5"].value, rel=1e-12)
    assert resultado.tc.promedio == pytest.approx(ws["P5"].value, rel=1e-12)
    assert resultado.tc.sugerido == 3  # 2,63 h hacia arriba; Fabián adoptó 4 h
    assert resultado.duracion_h == ws["Q5"].value


def test_lluvia(libro):
    ws = libro["LLUVIA"]
    tabla = [tuple(ws.cell(f, c).value for c in range(2, 6)) for f in range(6, 13)]
    assert [(p.recurrencia, p.a, p.b, p.c) for p in modelo.ejemplo().lluvia] == tabla


@pytest.mark.parametrize("k, col", [(0, 2), (1, 8), (2, 14)])  # R = 5, 10, 50 en B, H, N
def test_tormenta_de_diseno(libro, resultado, k, col):
    ws = libro["Tormenta Diseno"]
    t = resultado.tormentas[k]
    assert len(t.duracion) == 24
    for i in range(24):
        fila = 8 + i
        esperado = [ws.cell(fila, col + j).value for j in range(5)]
        obtenido = [t.duracion[i], t.intensidad[i], t.acumulada[i], t.parcial[i], t.bloques[i]]
        assert obtenido == pytest.approx(esperado, rel=1e-12), f"fila {fila}"
