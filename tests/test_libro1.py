"""Caso chico de Libro1.xlsx: hoja MUR y el mismo caso con L = 1000 m."""

import pytest

from racional.core import hidrograma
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


def test_longitud_1000_con_velocidad_del_conducto():
    """L = 1000 m y el retardo L/V del conducto (como RACIONAL.EXE)."""
    res = hidrograma.calcular(obra(1000))
    esperado = {1: (0.095, 8, 20), 2: (0.135, 15, 17), 3: (0.154, 32, 17), 4: (0.255, 49, 15),
                5: (0.135, 15, 17), 6: (0.366, 40, 13)}
    for i, (q, t, tr) in esperado.items():
        assert (round(res[i].q_max, 3), res[i].t_q_max, res[i].tr) == (q, t, tr)


def test_longitud_1000_con_v_fija_de_libro1():
    o = obra(1000)
    for n in o.nodos.values():
        n.v_fija = 0.5  # columna Vesc de Libro1: TV = 1000 / 0,5 / 60 = 33 min
    res = hidrograma.calcular(o)
    assert all(r.origen_tv == "V fija" for r in res.values())
    assert res[1].tr == 33  # el resto del redondeo (+20 s) se arrastra aguas abajo
    assert res[6].q_max == pytest.approx(0.275, abs=0.001)
    assert res[6].t_q_max == 58
