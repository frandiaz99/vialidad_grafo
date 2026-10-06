"""Regresión contra corridas reales del RACIONAL.EXE original (archivos PRT y TMP).

El cálculo reproduce el del programa original al centésimo: AC(t) de cada nodo (los 240 valores del
TMP), Qmáx, TQmáx, retardo y caudal del sumidero.
"""

from pathlib import Path

import numpy as np
import pytest

from racional.core import hidrograma
from racional.io import legacy as L

BASE = Path(__file__).resolve().parents[1]
RAIZ = BASE / "Método Racional" / "Método Racional"
OBRA_A = RAIZ / "RACIONAL"
ESM = RAIZ / "Racional Programa Original" / "Racional subrutinas"
MB = BASE / "b10" / "b10"


def _comparar(obra, prt, tmp):
    res = hidrograma.calcular(obra)
    for k, nid in enumerate(obra.nodos):
        r, p, t, h = res[nid], prt[k], tmp[k], res[nid].hidraulica
        ctx = f"nodo {nid}"
        assert float(hidrograma._redondeo_fortran(r.q_max)) == pytest.approx(p.q_max, abs=1e-9), ctx
        assert r.t_q_max == p.t_q_max, ctx
        assert r.tr == t.tr, ctx
        assert r.dif == pytest.approx(t.dif, abs=0.05), ctx  # V en doble precisión
        assert np.abs(hidrograma._redondeo_fortran(r.ac) - t.ac).max() < 1e-9, ctx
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


@pytest.mark.skipif(not MB.exists(), reason="faltan los archivos de la obra MB")
def test_mb_100_nodos_lluvia_10_anios():
    """Obra MB (planilla MB-PLANILLA-MUR-10años): nodo 100 = 8,63 m³/s a los 34 min."""
    obra = L.obra_desde_control(MB / "D")
    assert obra.lluvia.nombre == "R=10" and len(obra.nodos) == 100
    res = _comparar(obra, L.leer_prt(MB / "PRT"), L.leer_tmp(MB / "TMP"))
    assert (round(res[100].q_max, 2), res[100].t_q_max) == (8.63, 34)
    assert "100 nodos dan el mismo" in L.verificar_contra_prt(obra, res, MB / "PRT")


@pytest.mark.skipif(not MB.exists(), reason="faltan los archivos de la obra MB")
def test_mb_sin_prt_avisa_y_sobreestima():
    """Sin PRT no hay conductos: retardo 0 en todos los tramos y caudales mayores (13,5 en vez de 8,63)."""
    obra = L.obra_desde_archivos(MB / "DATOS", mtr=MB / "MTR", lluvia=MB / "LLUVIA10")
    assert any("Falta el archivo PRT" in a for a in obra.avisos)
    res = hidrograma.calcular(obra)
    assert all(r.tr == 0 for r in res.values())
    assert res[100].q_max > 13
    assert hidrograma.avisos_generales(res)[0].startswith("ATENCIÓN: 100 de 100 tramos")
