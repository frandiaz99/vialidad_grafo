"""Dimensionamiento hidráulico de conductos con la fórmula de Manning.

Port de CRCLR.FOR (circular), RCTNGLR.FOR (rectangular), TRPCL.FOR (trapecial),
PHI_V_H.FOR, F_RCNL6.FOR, INTRVL.FOR y DCTMC.FOR.

Manning:  V = (1/n) * R^(2/3) * S^(1/2),   Q = V * Area,   R = Area / Perimetro

Unidades: Q en m3/s, dimensiones en m, pendiente S en m/m (el original la pide
en por mil). Para cada sección el usuario da todas las variables menos una (la
incógnita, ``None``) y se despeja esa.

En la sección circular, ``phi`` es el ángulo central (radianes) del segmento
SECO del caño: phi = 0 es caño lleno y phi = 2*pi es caño vacío. El caudal
máximo a sección parcialmente llena ocurre con phi = 1.00507815
(tirante = 0.938 D).
"""

from __future__ import annotations

import math
from dataclasses import dataclass, replace
from typing import Callable

PHI_QMAX = 1.00507815  # llenado de caudal máximo (h = 0.938 D)
K_QMAX = 0.33528  # Q = K * D^(8/3) * S^0.5 / n  con phi = PHI_QMAX
K_VMAX = 0.43811  # V = K * D^(2/3) * S^0.5 / n  con phi = PHI_QMAX
TIPOS = ("C", "R", "T")


class ErrorHidraulico(ValueError):
    pass


@dataclass
class SeccionSpec:
    """Datos de diseño de un tramo. ``None`` marca la incógnita a despejar."""

    tipo: str = "C"  # C circular, R rectangular, T trapecial
    nc: int = 1  # cantidad de conductos en paralelo
    n: float = 0.013  # rugosidad de Manning
    pendiente: float | None = None  # m/m
    diametro: float | None = None  # C
    base: float | None = None  # R, T
    tirante: float | None = None  # R, T: tirante (altura de agua)
    talud: float | None = None  # T: talud m (horizontal : vertical)
    presion: bool = False  # R con pendiente incógnita: calcular a sección llena
    diametro_min: float = 0.0  # C con diámetro incógnita
    paso_comercial: float = 0.10  # C: diámetros múltiplos de este valor
    h1: float | None = None  # R, T: altura total del conducto (solo se informa)


@dataclass
class ResultadoHidraulico:
    tipo: str
    nc: int
    n: float
    q_total: float  # m3/s que debe conducir el conjunto
    q_conducto: float  # m3/s por conducto
    pendiente: float  # m/m
    velocidad: float  # m/s
    tirante: float  # m
    area: float  # m2 mojada por conducto
    diametro: float = 0.0
    base: float = 0.0
    talud: float = 0.0
    phi: float = 0.0
    presion: bool = False
    capacidad: float = 0.0  # m3/s por conducto = V * area
    incognita: str = ""
    h1: float | None = None

    @property
    def dimension(self) -> float:
        """D para circulares, B para rectangulares/trapeciales (columna Z del PRT)."""
        return self.diametro if self.tipo == "C" else self.base


# ---------------------------------------------------------------------------
# Búsqueda de raíces (INTRVL + DCTMC): avanza con un paso hasta encontrar un
# cambio de signo y luego bisecciona.
# ---------------------------------------------------------------------------


def _raiz(f: Callable[[float], float], x0: float, paso: float, cota: float, tol: float = 1e-10) -> float:
    x1 = x0
    y1 = f(x1)
    while True:
        x2 = x1 + paso
        if x2 > cota:
            raise ErrorHidraulico("No se encontró solución en el rango de búsqueda (cota superior alcanzada)")
        y2 = f(x2)
        if y1 == 0:
            return x1
        if math.copysign(1, y1) != math.copysign(1, y2):
            break
        x1, y1 = x2, y2
    a, b, ya = x1, x2, y1
    for _ in range(200):
        m = 0.5 * (a + b)
        ym = f(m)
        if abs(b - a) < tol or ym == 0:
            return m
        if math.copysign(1, ym) == math.copysign(1, ya):
            a, ya = m, ym
        else:
            b = m
    return 0.5 * (a + b)


# ---------------------------------------------------------------------------
# Circular
# ---------------------------------------------------------------------------


def _area_circ(d: float, phi: float) -> float:
    return d**2 * (math.pi / 4 - (phi - math.sin(phi)) / 8)


def _q_circ(d: float, phi: float, s: float, n: float) -> float:
    return (math.pi / 4 - (phi - math.sin(phi)) / 8) ** (5 / 3) / n * s**0.5 * d ** (8 / 3) / (math.pi - phi / 2) ** (2 / 3)


def _v_circ(d: float, phi: float, s: float, n: float) -> float:
    return s**0.5 / n * ((math.pi / 4 - (phi - math.sin(phi)) / 8) / (math.pi - phi / 2) * d) ** (2 / 3)


def _tirante_circ(d: float, phi: float) -> float:
    return 0.5 * (1 + math.cos(phi / 2)) * d


def _phi_para_q(q: float, d: float, s: float, n: float) -> float:
    """PHI_V_H: ángulo seco phi tal que el caño conduce exactamente q."""
    return _raiz(lambda phi: q - _q_circ(d, phi, s, n), PHI_QMAX, 0.1, 2 * math.pi)


def _circular(q: float, spec: SeccionSpec) -> dict:
    d, s, n = spec.diametro, spec.pendiente, spec.n
    if d and s:
        # Caño existente: verifica capacidad, si no alcanza trabaja a presión.
        qc = _q_circ(d, PHI_QMAX, s, n)
        if qc >= q:
            phi = _phi_para_q(q, d, s, n)
            return dict(diametro=d, pendiente=s, phi=phi, velocidad=_v_circ(d, phi, s, n),
                        tirante=_tirante_circ(d, phi), presion=False, incognita="verificación")
        v = 4 * q / (math.pi * d**2)
        s_p = 10.294 * (n * q) ** 2 / d**5.333
        return dict(diametro=d, pendiente=s_p, phi=0.0, velocidad=v, tirante=d, presion=True,
                    incognita="verificación")
    if d and not s:
        # Dado el diámetro se calcula la pendiente (a llenado de caudal máximo).
        s = (q * n / d ** (8 / 3) / K_QMAX) ** 2
        v = 1 / n * s**0.5 * d ** (2 / 3) * K_VMAX
        return dict(diametro=d, pendiente=s, phi=PHI_QMAX, velocidad=v, tirante=0.938 * d,
                    presion=False, incognita="pendiente")
    if s and not d:
        # Dada la pendiente se calcula el diámetro y se lleva al comercial.
        d = (q * n / s**0.5 / K_QMAX) ** (3 / 8)
        paso = spec.paso_comercial
        if d < spec.diametro_min:
            d = spec.diametro_min
        elif paso and paso > 0:
            resto = math.fmod(d, paso)
            if resto == 0:
                return dict(diametro=d, pendiente=s, phi=PHI_QMAX, velocidad=_v_circ(d, PHI_QMAX, s, n),
                            tirante=_tirante_circ(d, PHI_QMAX), presion=False, incognita="diámetro")
            d = round(d - resto + paso, 10)
        phi = _phi_para_q(q, d, s, n)
        return dict(diametro=d, pendiente=s, phi=phi, velocidad=_v_circ(d, phi, s, n),
                    tirante=_tirante_circ(d, phi), presion=False, incognita="diámetro")
    raise ErrorHidraulico("Circular: la pendiente y el diámetro no pueden faltar simultáneamente")


# ---------------------------------------------------------------------------
# Rectangular y trapecial (el rectangular es un trapecial con talud 0)
# ---------------------------------------------------------------------------


def _q_trap(b: float, h: float, m: float, s: float, n: float) -> float:
    area = b * h + m * h**2
    per = b + 2 * h * math.sqrt(1 + m**2)
    if area <= 0 or per <= 0:
        return 0.0
    return 1 / n * (area / per) ** (2 / 3) * s**0.5 * area


def _v_trap(b: float, h: float, m: float, s: float, n: float) -> float:
    area = b * h + m * h**2
    per = b + 2 * h * math.sqrt(1 + m**2)
    return 1 / n * (area / per) ** (2 / 3) * s**0.5


def _rectangular(q: float, spec: SeccionSpec) -> dict:
    b, h, s, n = spec.base, spec.tirante, spec.pendiente, spec.n
    faltan = [c for c, v in (("base", b), ("pendiente", s), ("tirante", h)) if not v]
    if len(faltan) != 1:
        raise ErrorHidraulico("Rectangular: debe faltar exactamente una de base, pendiente o tirante")
    inc = faltan[0]
    presion = False
    if inc == "base":
        b = _raiz(lambda x: q - _q_trap(x, h, 0.0, s, n), 1e-6, 1.0, 100.0)
    elif inc == "tirante":
        h = _raiz(lambda x: q - _q_trap(b, x, 0.0, s, n), 1e-6, 1.0, 100.0)
    else:
        if spec.presion:
            s = q**2 * n**2 * (2 * b + 2 * h) ** (4 / 3) / (b * h) ** (10 / 3)
            presion = True
        else:
            s = q**2 * n**2 * (b + 2 * h) ** (4 / 3) / (b * h) ** (10 / 3)
    # El original calcula V siempre con el perímetro de canal abierto (B + 2H).
    v = 1 / n * (b * h / (b + 2 * h)) ** (2 / 3) * s**0.5
    return dict(base=b, tirante=h, pendiente=s, velocidad=v, talud=0.0, presion=presion, incognita=inc)


def _trapecial(q: float, spec: SeccionSpec) -> dict:
    b, h, s, m, n = spec.base, spec.tirante, spec.pendiente, spec.talud, spec.n
    faltan = [c for c, v in (("base", b), ("pendiente", s), ("tirante", h), ("talud", m)) if v is None or v == 0]
    if len(faltan) != 1:
        raise ErrorHidraulico("Trapecial: debe faltar exactamente una de base, pendiente, tirante o talud")
    inc = faltan[0]
    if inc == "base":
        b = _raiz(lambda x: q - _q_trap(x, h, m, s, n), 1e-6, 1.0, 100.0)
    elif inc == "tirante":
        h = _raiz(lambda x: q - _q_trap(b, x, m, s, n), 1e-6, 1.0, 100.0)
    elif inc == "talud":
        m = _raiz(lambda x: q - _q_trap(b, h, x, s, n), 1e-6, 0.1, 10.0)
    else:
        s = q**2 * n**2 * (b + 2 * h * math.sqrt(1 + m**2)) ** (4 / 3) / (b * h + m * h**2) ** (10 / 3)
    return dict(base=b, tirante=h, pendiente=s, talud=m, velocidad=_v_trap(b, h, m, s, n),
                presion=False, incognita=inc)


# ---------------------------------------------------------------------------


def dimensionar(q_total: float, spec: SeccionSpec) -> ResultadoHidraulico:
    """Dimensiona ``spec.nc`` conductos iguales para conducir ``q_total`` m3/s."""
    tipo = (spec.tipo or "").upper()
    if tipo not in TIPOS:
        raise ErrorHidraulico(f"Tipo de conducto '{spec.tipo}' no previsto (C, R o T)")
    nc = int(spec.nc or 0)
    if nc < 1:
        if tipo == "T":
            nc = 1
        else:
            raise ErrorHidraulico("El número de conductos no puede ser menor que 1")
    if not spec.n or spec.n <= 0:
        raise ErrorHidraulico("El n de Manning debe ser mayor que cero")
    spec = replace(spec, tipo=tipo, nc=nc)
    q = q_total / nc
    if q <= 0:
        raise ErrorHidraulico("Caudal nulo: no hay nada que dimensionar")

    if tipo == "C":
        r = _circular(q, spec)
        area = _area_circ(r["diametro"], r["phi"])
    elif tipo == "R":
        r = _rectangular(q, spec)
        area = r["base"] * r["tirante"]
    else:
        r = _trapecial(q, spec)
        area = r["base"] * r["tirante"] + r["talud"] * r["tirante"] ** 2

    return ResultadoHidraulico(
        tipo=tipo, nc=nc, n=spec.n, q_total=q_total, q_conducto=q,
        area=area, capacidad=r["velocidad"] * area, h1=spec.h1, **r,
    )
