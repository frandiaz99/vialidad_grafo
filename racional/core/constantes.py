"""Constantes del cálculo (las mismas que el sistema antiguo tenía en el código Fortran).

No son datos del proyecto: salen de las unidades o de la geometría, por eso no se leen del Excel.
Se muestran como información en la hoja Obra y en la pantalla de parámetros.
"""

from __future__ import annotations

# Q (m3/s) = C * A (ha) * I (mm/h) / 360
CONV_M3S = 360.0
# Q (l/s) = C * A (ha) * I (mm/h) / 0.36
CONV_LS = 0.36
# Ángulo seco (rad) de un caño circular con el llenado de caudal máximo (tirante = 0.938 D)
PHI_QMAX = 1.00507815
# Manning con ese llenado: Q = K_QMAX * D^(8/3) * S^0.5 / n  y  V = K_VMAX * D^(2/3) * S^0.5 / n
K_QMAX = 0.33528
K_VMAX = 0.43811
# Manning a caño lleno: S = K_PRESION * (n * Q)^2 / D^5.333  (4^(10/3) / pi^2)
K_PRESION = 10.294
# Resolución temporal del cálculo
PASO_TIEMPO_MIN = 1

CONSTANTES = [
    ("Conversión a m³/s", CONV_M3S, "", "Q = C·A·I / 360 con A en ha e I en mm/h (1 ha·mm/h = 1/360 m³/s)"),
    ("Conversión a l/s (sumidero)", CONV_LS, "", "Q = C·A·I / 0,36: la misma conversión en litros por segundo"),
    ("Ángulo de llenado de caudal máximo", PHI_QMAX, "rad", "Caño circular: el caudal es máximo con tirante 0,938·D"),
    ("Coeficiente de caudal a llenado máximo", K_QMAX, "", "Manning con ese llenado: Q = 0,33528·D^(8/3)·S^½ / n"),
    ("Coeficiente de velocidad a llenado máximo", K_VMAX, "", "Manning con ese llenado: V = 0,43811·D^(2/3)·S^½ / n"),
    ("Coeficiente de caño a presión", K_PRESION, "", "Manning a caño lleno: S = 10,294·(n·Q)² / D^5,333"),
    ("Paso de tiempo", PASO_TIEMPO_MIN, "min", "Se calcula Q(t) minuto a minuto, igual que el sistema antiguo"),
]
