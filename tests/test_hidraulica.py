import math

import pytest

from racional.core.hidraulica import PHI_QMAX, ErrorHidraulico, SeccionSpec, dimensionar


def test_circular_dada_pendiente_redondea_diametro_comercial():
    r = dimensionar(0.46, SeccionSpec("C", 1, 0.013, pendiente=0.022))
    assert r.diametro == pytest.approx(0.5)  # teórico 0.452 m -> 0.50
    assert r.capacidad == pytest.approx(0.46, rel=1e-6)  # el tirante se ajusta al caudal
    # Con diámetro mínimo 0.60 m (como en Esmeraldas, PRT63 nodo 1)
    r = dimensionar(0.46, SeccionSpec("C", 1, 0.013, pendiente=0.022, diametro_min=0.6))
    assert r.diametro == pytest.approx(0.6)
    assert r.velocidad == pytest.approx(3.23, abs=0.01)


def test_circular_diametro_minimo():
    r = dimensionar(0.01, SeccionSpec("C", 1, 0.013, pendiente=0.01, diametro_min=0.4))
    assert r.diametro == 0.4


def test_circular_a_presion():
    r = dimensionar(2.0, SeccionSpec("C", 1, 0.013, pendiente=0.001, diametro=0.5))
    assert r.presion
    assert r.velocidad == pytest.approx(2.0 / (math.pi * 0.25 / 4))


def test_circular_dado_diametro_calcula_pendiente():
    r = dimensionar(1.0, SeccionSpec("C", 1, 0.013, diametro=1.0))
    assert r.phi == PHI_QMAX
    assert r.tirante == pytest.approx(0.938)
    assert r.capacidad == pytest.approx(1.0, rel=1e-3)


@pytest.mark.parametrize("incognita", ["base", "tirante", "pendiente"])
def test_rectangular_ida_y_vuelta(incognita):
    completo = dict(base=0.8, tirante=0.5, pendiente=0.002)
    spec = SeccionSpec("R", 1, 0.015, **{**completo, incognita: None})
    q = 1 / 0.015 * (0.4 / 1.8) ** (2 / 3) * 0.002**0.5 * 0.4
    r = dimensionar(q, spec)
    assert getattr(r, incognita) == pytest.approx(completo[incognita], rel=1e-4)


@pytest.mark.parametrize("incognita", ["base", "tirante", "pendiente", "talud"])
def test_trapecial_ida_y_vuelta(incognita):
    b, h, s, m, n = 0.4, 0.3, 0.005, 1.0, 0.02
    area = b * h + m * h**2
    q = 1 / n * (area / (b + 2 * h * math.sqrt(1 + m**2))) ** (2 / 3) * s**0.5 * area
    completo = dict(base=b, tirante=h, pendiente=s, talud=m)
    r = dimensionar(q, SeccionSpec("T", 1, n, **{**completo, incognita: None}))
    assert getattr(r, incognita) == pytest.approx(completo[incognita], rel=1e-4)


def test_dos_conductos_reparten_caudal():
    r = dimensionar(0.28, SeccionSpec("T", 2, 0.02, pendiente=0.0086, base=0.4, talud=1.0))
    assert r.q_conducto == pytest.approx(0.14)


def test_errores():
    with pytest.raises(ErrorHidraulico):
        dimensionar(1.0, SeccionSpec("C", 1, 0.013))
    with pytest.raises(ErrorHidraulico):
        dimensionar(1.0, SeccionSpec("X", 1, 0.013, pendiente=0.01))
    with pytest.raises(ErrorHidraulico):
        dimensionar(1.0, SeccionSpec("C", 1, 0.0, pendiente=0.01))
