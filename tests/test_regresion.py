"""Regresión contra corridas reales del RACIONAL.EXE original (archivos PRT y TMP)."""

from pathlib import Path

import pytest

from racional.core import hidrograma
from racional.io import legacy as L

RAIZ = Path(__file__).resolve().parents[1] / "Método Racional" / "Método Racional"
OBRA_A = RAIZ / "RACIONAL"
ESM = RAIZ / "Racional Programa Original" / "Racional subrutinas"


def _comparar(obra, prt, tmp):
    obra.parametros.redondeo_legacy = True
    res = hidrograma.calcular(obra)
    for k, nid in enumerate(obra.nodos):
        r, p, t, h = res[nid], prt[k], tmp[k], res[nid].hidraulica
        ctx = f"nodo {nid}"
        assert round(r.q_max, 2) == pytest.approx(p.q_max, abs=0.001), ctx
        if r.t_q_max != p.t_q_max:
            # empate numérico: el original trabaja en precisión simple
            assert r.q[p.t_q_max - 1] == pytest.approx(r.q_max, rel=1e-3), ctx
        assert r.tr == t.tr, ctx
        assert r.dif == pytest.approx(t.dif, abs=0.05), ctx
        assert h.velocidad == pytest.approx(p.velocidad, abs=0.006), ctx
        assert h.tirante == pytest.approx(p.tirante, abs=0.006), ctx
        assert r.q_sumidero == pytest.approx(p.q_sumidero, abs=0.006), ctx
        if h.tipo == "C":
            assert h.phi == pytest.approx(p.phi, abs=1e-3), ctx
    return res


@pytest.mark.skipif(not OBRA_A.exists(), reason="faltan los archivos originales")
def test_obra_a_99_nodos_trapeciales():
    obra = L.obra_desde_archivos(OBRA_A / "DATOS", lluvia=OBRA_A / "LLUVIA02", izq=OBRA_A / "IZQ",
                                 ttl=OBRA_A / "TTL", prt=OBRA_A / "PRT", mtr_de_izq=True)
    assert len(obra.nodos) == 99
    _comparar(obra, L.leer_prt(OBRA_A / "PRT"), L.leer_tmp(OBRA_A / "TMP"))


@pytest.mark.skipif(not ESM.exists(), reason="faltan los archivos originales")
def test_obra_b_41_nodos_circulares():
    obra = L.obra_desde_archivos(ESM / "DTS6", mtr=ESM / "MTR6", lluvia=ESM / "LLUVIA3", izq=ESM / "IZQ6",
                                 ttl=ESM / "TTL63", prt=ESM / "PRT63")
    assert len(obra.nodos) == 41
    assert obra.parametros.duracion_lluvia == 60
    _comparar(obra, L.leer_prt(ESM / "PRT63"), L.leer_tmp(ESM / "TMP63", 60))


@pytest.mark.skipif(not OBRA_A.exists(), reason="faltan los archivos originales")
def test_ac_acumulado_igual_a_tmp():
    obra = L.obra_desde_archivos(OBRA_A / "DATOS", lluvia=OBRA_A / "LLUVIA02", izq=OBRA_A / "IZQ",
                                 prt=OBRA_A / "PRT", mtr_de_izq=True)
    obra.parametros.redondeo_legacy = True
    res = hidrograma.calcular(obra)
    for k, t in enumerate(L.leer_tmp(OBRA_A / "TMP")[:99]):
        assert abs(res[t.nodo].ac - t.ac).max() < 0.0151, f"nodo {t.nodo}"
