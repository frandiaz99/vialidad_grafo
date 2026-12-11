"""Regresión con una obra inventada en el formato del sistema Fortran (tests/datos/ejemplo_legacy).

El motor se verificó contra corridas reales del RACIONAL.EXE original (99 y 41 nodos) antes de
quitar esos datos del repositorio, que eran de obras reales. Los PRT y TMP de la obra inventada
los generó el motor ya verificado (tests/datos/generar_ejemplo_legacy.py), así que este test
detecta cualquier cambio en los resultados y prueba la lectura de todos los archivos viejos.
"""

from pathlib import Path

import pytest

from racional.core import hidrograma
from racional.io import legacy as L

EJEMPLO = Path(__file__).resolve().parent / "datos" / "ejemplo_legacy"


def _comparar(obra, prt, tmp):
    obra.parametros.redondeo_legacy = True
    res = hidrograma.calcular(obra)
    assert len(prt) == len(tmp) == len(obra.nodos)
    for k, nid in enumerate(obra.nodos):
        r, p, t, h = res[nid], prt[k], tmp[k], res[nid].hidraulica
        ctx = f"nodo {nid}"
        assert round(r.q_max, 2) == pytest.approx(p.q_max, abs=0.001), ctx
        assert r.t_q_max == p.t_q_max, ctx
        assert r.tr == t.tr, ctx
        assert r.dif == pytest.approx(t.dif, abs=0.05), ctx
        assert h.velocidad == pytest.approx(p.velocidad, abs=0.006), ctx
        assert h.tirante == pytest.approx(p.tirante, abs=0.006), ctx
        assert r.q_sumidero == pytest.approx(p.q_sumidero, abs=0.006), ctx
        if h.tipo == "C":
            assert h.phi == pytest.approx(p.phi, abs=1e-3), ctx
    return res


@pytest.mark.parametrize("mtr_de_izq", [False, True], ids=["con MTR", "red desde IZQ"])
def test_obra_inventada_12_nodos(mtr_de_izq):
    obra = L.obra_desde_archivos(EJEMPLO / "DATOS", mtr=EJEMPLO / "MTR", lluvia=EJEMPLO / "LLUVIA02",
                                 izq=EJEMPLO / "IZQ", ttl=EJEMPLO / "TTL", prt=EJEMPLO / "PRT",
                                 mtr_de_izq=mtr_de_izq)
    assert len(obra.nodos) == 12
    assert obra.nodos[11].anteriores == [9, 10]
    assert {n.seccion.tipo for n in obra.nodos.values()} == {"C", "R", "T"}
    res = _comparar(obra, L.leer_prt(EJEMPLO / "PRT"), L.leer_tmp(EJEMPLO / "TMP"))
    # El caudal no disminuye hacia aguas abajo
    assert res[12].q_max >= res[11].q_max >= res[9].q_max


def test_ac_acumulado_igual_a_tmp():
    obra = L.obra_desde_archivos(EJEMPLO / "DATOS", lluvia=EJEMPLO / "LLUVIA02", izq=EJEMPLO / "IZQ",
                                 prt=EJEMPLO / "PRT", mtr_de_izq=True)
    obra.parametros.redondeo_legacy = True
    res = hidrograma.calcular(obra)
    for t in L.leer_tmp(EJEMPLO / "TMP"):
        assert abs(res[t.nodo].ac - t.ac).max() < 0.0151, f"nodo {t.nodo}"


def test_diametro_dado_se_reconoce_en_el_prt():
    """En el PRT, φ = 1,005078 indica que se dio el diámetro y se calculó la pendiente."""
    obra = L.obra_desde_archivos(EJEMPLO / "DATOS", mtr=EJEMPLO / "MTR", lluvia=EJEMPLO / "LLUVIA02",
                                 prt=EJEMPLO / "PRT")
    assert obra.nodos[5].seccion.diametro == 1.0 and obra.nodos[5].seccion.pendiente is None
    assert obra.nodos[1].seccion.pendiente == pytest.approx(0.003)
