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


def formula_de_tabla(valores, tolerancia: float = 0.002) -> tuple[float, float, float] | None:
    """Busca a, b, c tales que I(d) = a·d^b − c reproduzca la tabla (d = 1, 2, …).

    Las tablas LLUVIAxx del sistema antiguo se generaron con una fórmula y están redondeadas a 2 decimales,
    así que se recupera exacta (p. ej. LLUVIA02 -> 343; -0,481; 12). Devuelve None si ninguna fórmula de esa
    forma reproduce la tabla con un error relativo menor que ``tolerancia`` (0,2 %).
    """
    i = np.asarray(valores, dtype=float)
    if len(i) < 10 or np.any(i <= 0):
        return None
    d = np.arange(1, len(i) + 1, dtype=float)

    def ajuste(b):
        x = np.column_stack([d**b, -np.ones_like(d)])
        (a, c), *_ = np.linalg.lstsq(x, i, rcond=None)
        return a, c, float(np.max(np.abs(x @ np.array([a, c]) - i) / i))

    # b por sección áurea (para cada b, a y c salen por mínimos cuadrados)
    lo, hi = -2.0, -0.01
    g = (np.sqrt(5) - 1) / 2
    for _ in range(80):
        m1, m2 = hi - g * (hi - lo), lo + g * (hi - lo)
        if ajuste(m1)[2] < ajuste(m2)[2]:
            hi = m2
        else:
            lo = m1
    b = (lo + hi) / 2
    a, c, _ = ajuste(b)
    # coeficientes redondeados como se escriben (b con 3 decimales; si no alcanza, con 4)
    for decimales_b in (3, 4):
        br = round(b, decimales_b)
        x = np.column_stack([d**br, -np.ones_like(d)])
        (ar, cr), *_ = np.linalg.lstsq(x, i, rcond=None)
        ar, cr = round(float(ar), 2), round(float(cr), 2)
        if abs(cr) < 0.05:
            cr = 0.0
        if ar > 0 and np.max(np.abs(ar * d**br - cr - i) / i) < tolerancia:
            return ar, float(br), cr
    return None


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

    def ecuacion(self) -> str:
        """Texto de la fórmula: el cargado; si no, el de a, b, c; si es una tabla, la fórmula que la reproduce
        (formula_de_tabla). Vacío si la tabla no responde a una fórmula I = a·d^b − c."""
        if (self.formula or "").strip():
            return self.formula.strip()
        coef = self.coeficientes or formula_de_tabla(self.valores)
        return texto_formula(*coef) if coef else ""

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
