"""Caso chico de Libro1.xlsx: hoja MUR (hidrogramas) y hoja Datos (método clásico)."""

import pytest

from racional.core import clasico, hidrograma
from racional.core.hidraulica import SeccionSpec
from racional.core.lluvia import CurvaIDF
from racional.core.modelo import Isocrona, Nodo, Obra, Parametros

TC_A = {1: (8, 0.5), 2: (15, 1.0), 3: (7, 0.25), 4: (25, 2.0), 5: (15, 1.0), 6: (20, 1.5)}
ANT = {1: [], 2: [], 3: [1, 2], 4: [3], 5: [], 6: [4, 5]}
D_MUR = {1: 0.4, 2: 0.5, 3: 0.6, 4: 0.7, 5: 0.5, 6: 0.9}


def obra(longitud, modo="L/V", tv=3, t_inicio=5):
    o = Obra(nombre="Libro1", lluvia=CurvaIDF.desde_formula(343, -0.481, 12),
             parametros=Parametros(modo_tv=modo, tv_constante=tv))
    for i, (tc, a) in TC_A.items():
        o.agregar(Nodo(i, longitud, [Isocrona(t_inicio, 0, 0.6), Isocrona(tc, a, 0.6)], ANT[i],
                       SeccionSpec("C", 1, 0.013, 0.002, D_MUR[i])))
    return o


def test_lluvia_formula_igual_a_lluvia02():
    c = CurvaIDF.desde_formula(343, -0.481, 12)
    assert c.intensidad(1) == pytest.approx(331.0)
    assert c.intensidad(15) == pytest.approx(81.24, abs=0.005)
    assert c.intensidad(240) == pytest.approx(12.57, abs=0.005)


def test_hoja_mur():
    res = hidrograma.calcular(obra(1.0))
    esperado = {  # nodo: (Q, TQmax, V, H) de la hoja MUR
        1: (0.10, 8, 0.84, 0.34), 2: (0.14, 15, 0.96, 0.34), 3: (0.24, 15, 1.09, 0.43),
        4: (0.38, 25, 1.22, 0.53), 5: (0.14, 15, 0.96, 0.34), 6: (0.66, 20, 1.42, 0.62),
    }
    for i, (q, t, v, h) in esperado.items():
        r = res[i]
        assert round(r.q_max, 2) == q
        assert r.t_q_max == t
        assert round(r.hidraulica.velocidad, 2) == v
        assert round(r.hidraulica.tirante, 2) == h


def test_hoja_datos_metodo_clasico():
    res = clasico.calcular(obra(1000, "constante", 33))
    esperado = {1: (0.5, 8, 0.10), 2: (1.0, 15, 0.14), 3: (1.75, 48, 0.12),
                4: (3.75, 81, 0.18), 5: (1.0, 15, 0.14), 6: (6.25, 114, 0.24)}
    for i, (a, tc, q) in esperado.items():
        assert res[i].area == pytest.approx(a)
        assert res[i].tc == tc
        assert round(res[i].q, 2) == q


def test_hidrograma_nunca_menor_que_clasico():
    rh = hidrograma.calcular(obra(1000, "constante", 33))
    rc = clasico.calcular(obra(1000, "constante", 33))
    for i in TC_A:
        assert rh[i].q_max >= rc[i].q - 1e-9
    assert rh[6].q_max == pytest.approx(0.275, abs=0.001)
    assert rh[6].t_q_max == 58
