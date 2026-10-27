"""Tormenta de diseño por el método de bloques alternados (hoja Tormenta Diseno)."""

from __future__ import annotations

import math
from dataclasses import dataclass, field

from .lluvia import Parametros


def duraciones(duracion_min: float, intervalo_min: float) -> list[float]:
    """d = Δt, 2Δt, …; si Δt no divide la duración, el último paso es más corto y termina en la duración."""
    if intervalo_min <= 0:
        raise ValueError("El intervalo debe ser mayor que 0")
    if duracion_min < intervalo_min:
        raise ValueError("La duración debe ser mayor o igual que el intervalo")
    n = math.ceil(duracion_min / intervalo_min - 1e-9)
    return [min(intervalo_min * k, duracion_min) for k in range(1, n + 1)]


def bloques_alternados(parciales: list[float]) -> list[float]:
    """Máximo en el centro y los siguientes alternando a la derecha y a la izquierda.

    Con n bloques el mayor va en la posición ceil(n/2) (contando desde 1), el 2.º a su derecha,
    el 3.º a su izquierda, y así; los menores quedan en los extremos (igual que la planilla).
    """
    n = len(parciales)
    orden = sorted(parciales, reverse=True)
    resultado = [0.0] * n
    centro = math.ceil(n / 2) - 1
    for k, valor in enumerate(orden):
        paso = (k + 1) // 2
        resultado[centro + paso if k % 2 else centro - paso] = valor
    return resultado


@dataclass
class Tormenta:
    recurrencia: float
    parametros: Parametros
    duracion: list[float] = field(default_factory=list)  # min
    intensidad: list[float] = field(default_factory=list)  # mm/h
    acumulada: list[float] = field(default_factory=list)  # mm
    parcial: list[float] = field(default_factory=list)  # mm
    bloques: list[float] = field(default_factory=list)  # mm


def calcular(p: Parametros, duracion_min: float, intervalo_min: float) -> Tormenta:
    d = duraciones(duracion_min, intervalo_min)
    i = [p.intensidad(x) for x in d]
    acum = [ii * dd / 60 for ii, dd in zip(i, d)]
    parcial = [acum[0]] + [acum[k] - acum[k - 1] for k in range(1, len(acum))]
    return Tormenta(p.recurrencia, p, d, i, acum, parcial, bloques_alternados(parcial))
