"""Curvas intensidad-duración (IDF).

Equivale a los archivos LLUVIA02/05/10/50 del sistema original: un valor de
intensidad I (mm/h) por cada duración d = 1, 2, ..., N minutos.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np


def texto_formula(a: float, b: float, c: float = 0.0) -> str:
    """Texto de la fórmula como en las planillas: "I = 343 x d-0.481 - 12"."""
    texto = f"I = {a:g} x d{b:g}"
    if c > 0:
        texto += f" - {c:g}"
    elif c < 0:
        texto += f" + {-c:g}"
    return texto


@dataclass
class CurvaIDF:
    """Intensidad de lluvia por minuto de duración.

    ``valores[d - 1]`` es la intensidad (mm/h) para una lluvia de ``d`` minutos.
    """

    valores: np.ndarray
    nombre: str = ""
    recurrencia: float | None = None  # años
    formula: str = ""  # texto descriptivo, p. ej. "I = 343 * d^-0.481 - 12"
    coeficientes: tuple[float, float, float] | None = None  # (a, b, c) si viene de fórmula
    avisos: list[str] = field(default_factory=list)

    @property
    def duracion_max(self) -> int:
        return len(self.valores)

    def intensidad(self, d: int) -> float:
        """I(d) en mm/h. Duraciones fuera de rango se recortan a [1, N]."""
        d = int(d)
        if d < 1:
            d = 1
        if d > self.duracion_max:
            d = self.duracion_max
        return float(self.valores[d - 1])

    @classmethod
    def desde_formula(
        cls,
        a: float,
        b: float,
        c: float = 0.0,
        duracion_max: int = 240,
        recurrencia: float | None = None,
        nombre: str = "",
    ) -> "CurvaIDF":
        """Curva ``I = a * d^b - c`` (b negativo), p. ej. 343, -0.481, 12."""
        d = np.arange(1, duracion_max + 1, dtype=float)
        valores = a * d**b - c
        texto = texto_formula(a, b, c)
        return cls(valores=valores, nombre=nombre, recurrencia=recurrencia, formula=texto,
                   coeficientes=(a, b, c))

    @classmethod
    def desde_tabla(cls, valores, **kwargs) -> "CurvaIDF":
        return cls(valores=np.asarray(valores, dtype=float), **kwargs)
