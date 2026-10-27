import pytest

from tormenta.core import modelo
from tormenta.core.tormenta import bloques_alternados, duraciones


@pytest.mark.parametrize("n", [1, 2, 3, 5, 12, 24, 25])
def test_bloques_alternados(n):
    parciales = [float(n - k) for k in range(n)]  # decrecientes, como en la planilla
    b = bloques_alternados(parciales)
    centro = (n + 1) // 2 - 1
    assert sorted(b) == sorted(parciales)
    assert b[centro] == max(parciales)
    assert all(b[i] <= b[i + 1] for i in range(centro))  # crece hasta el centro
    assert all(b[i] >= b[i + 1] for i in range(centro, n - 1))  # y decrece después


def test_bloques_alternados_orden():
    # mayor en el centro, 2.º a la derecha, 3.º a la izquierda, …
    assert bloques_alternados([5, 4, 3, 2, 1]) == [1, 3, 5, 4, 2]
    assert bloques_alternados([6, 5, 4, 3, 2, 1]) == [2, 4, 6, 5, 3, 1]


def test_duraciones():
    assert duraciones(240, 10) == [10 * k for k in range(1, 25)]
    assert duraciones(240, 15)[-1] == 240 and len(duraciones(240, 15)) == 16
    assert duraciones(60, 25) == [25, 50, 60]
    with pytest.raises(ValueError):
        duraciones(240, 0)


def test_suma_igual_a_la_acumulada():
    r = modelo.calcular(modelo.ejemplo())
    for t in r.tormentas:
        assert sum(t.bloques) == pytest.approx(t.acumulada[-1])


def test_avisos_y_duracion_sugerida():
    c = modelo.ejemplo()
    c.duracion_h, c.intervalo_min = None, 25
    r = modelo.calcular(c)
    assert r.duracion_h == 3
    assert any("no divide" in a for a in r.avisos)
    c.duracion_h = 2
    assert any("menor que el Tc" in a for a in modelo.calcular(c).avisos)


def test_ida_y_vuelta_json():
    c = modelo.ejemplo()
    assert modelo.calculo_a_dict(modelo.calculo_desde_dict(modelo.calculo_a_dict(c))) == modelo.calculo_a_dict(c)
