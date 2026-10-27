"""Tiempo de concentración de una cuenca por cuatro métodos (hoja TC de la planilla).

L en km, H (desnivel) en m, S (pendiente) en m/m; resultados en horas.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field


@dataclass
class Cuenca:
    nombre: str = "C1"
    area_ha: float = 0.0
    lc_m: float = 0.0  # longitud del cauce principal
    cota_superior: float = 0.0
    cota_descarga: float = 0.0

    @property
    def area_km2(self) -> float:
        return self.area_ha / 100

    @property
    def lc_km(self) -> float:
        return self.lc_m / 1000

    @property
    def desnivel(self) -> float:
        return self.cota_superior - self.cota_descarga

    @property
    def pendiente(self) -> float:
        return self.desnivel / self.lc_m


def california(l_km: float, h_m: float) -> float:
    return (0.871 * l_km**3 / h_m) ** 0.385


def temez(l_km: float, s: float) -> float:
    return 0.3 * (l_km / s**0.25) ** 0.76


def snyder(l_km: float) -> float:
    # L en millas (1 mi = 1,60934 km); Lc = L/2
    return 1.2 * (l_km**2 / 2 / 1.60934) ** 0.3


def kirpich(l_km: float, s: float) -> float:
    return 0.06628 * l_km**0.77 / s**0.385


METODOS = ("California", "Temez", "Snyder", "Kirpich")


@dataclass
class ResultadoTc:
    metodos: dict[str, float] = field(default_factory=dict)
    promedio: float = 0.0
    sugerido: float = 0.0  # promedio redondeado hacia arriba a la hora entera


def calcular(c: Cuenca) -> ResultadoTc:
    if c.lc_m <= 0:
        raise ValueError("La longitud del cauce debe ser mayor que 0")
    if c.desnivel <= 0:
        raise ValueError("La cota superior debe ser mayor que la cota de descarga")
    l, h, s = c.lc_km, c.desnivel, c.pendiente
    valores = {
        "California": california(l, h),
        "Temez": temez(l, s),
        "Snyder": snyder(l),
        "Kirpich": kirpich(l, s),
    }
    promedio = sum(valores.values()) / len(valores)
    return ResultadoTc(valores, promedio, float(math.ceil(promedio - 1e-9)))
