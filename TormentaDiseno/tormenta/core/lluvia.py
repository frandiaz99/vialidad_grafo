"""Ecuación de la lluvia I = A / (d + B)^C (hoja LLUVIA de la planilla).

I en mm/h, d en minutos; A, B, C dependen de la recurrencia.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class Parametros:
    recurrencia: float  # años
    a: float
    b: float
    c: float

    def intensidad(self, d_min: float) -> float:
        return self.a / (d_min + self.b) ** self.c


# Tabla de la hoja LLUVIA de "TCpara Fran.xlsx"
TABLA_INICIAL = [
    Parametros(2, 869.05, 6.55, 0.74),
    Parametros(5, 1136.13, 6.45, 0.77),
    Parametros(10, 1546.17, 8.39, 0.74),
    Parametros(20, 1589.80, 7.13, 0.74),
    Parametros(25, 1671.24, 7.35, 0.76),
    Parametros(50, 2096.84, 8.31, 0.77),
    Parametros(100, 2040.37, 7.06, 0.74),
]
