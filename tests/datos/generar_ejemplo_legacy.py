"""Genera ``ejemplo_legacy/``: una obra INVENTADA en el formato de archivos del sistema Fortran.

Reemplaza a las obras reales que se usaban en los tests. La red, las áreas y la lluvia son
inventadas. Los archivos de resultados (``PRT`` y ``TMP``) los escribe este mismo programa con el
motor de Python, que antes se verificó contra el ``RACIONAL.EXE`` original con obras reales; sirven
como prueba de regresión (detectan si un cambio altera los resultados) y para probar la lectura
de todos los formatos.

    python tests/datos/generar_ejemplo_legacy.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ))

from racional.core import hidrograma  # noqa: E402
from racional.core.hidraulica import SeccionSpec  # noqa: E402
from racional.core.lluvia import CurvaIDF  # noqa: E402
from racional.core.modelo import Isocrona, Nodo, Obra, Parametros  # noqa: E402
from racional.io import legacy  # noqa: E402

DESTINO = Path(__file__).resolve().parent / "ejemplo_legacy"
NOMBRE = "Barrio Ejemplo (datos inventados)"
DLLV = 240
# Lluvia inventada: I = 300 · d^-0,5 − 10 para R=2 y factores para las otras recurrencias
A, B, C = 300.0, -0.5, 10.0
RECURRENCIAS = {"02": 1.0, "05": 1.2, "10": 1.35, "50": 1.6}

C_ = lambda **kw: SeccionSpec("C", 1, 0.013, **kw)  # noqa: E731
T_ = lambda **kw: SeccionSpec("T", 1, 0.025, talud=1.5, **kw)  # noqa: E731

# id: (longitud m, isócronas [(t, A ha, C)], anteriores, sección, rótulo de conducto, cuenca, descarga en)
RED = {
    1: (120, [(5, 0.0, 0.55), (12, 0.8, 0.55)], [], C_(pendiente=0.003), "Calle A", "A1", 3),
    2: (90, [(5, 0.0, 0.60), (9, 0.4, 0.60), (14, 1.1, 0.60)], [], C_(pendiente=0.003), "Calle B", "A2", 3),
    3: (150, [(5, 0.0, 0.50), (10, 0.6, 0.50)], [1, 2], C_(pendiente=0.0025), "Calle C", "A3", 5),
    4: (110, [(5, 0.0, 0.45), (18, 1.5, 0.45)], [], C_(pendiente=0.004), "Pasaje D", "A4", 5),
    5: (200, [(5, 0.0, 0.50), (11, 0.9, 0.50)], [3, 4], C_(diametro=1.0), "Avenida E", "A5", 9),
    6: (180, [(5, 0.0, 0.35), (20, 2.5, 0.35)], [], T_(pendiente=0.0015, base=0.8), "Zanja F", "B1", 8),
    7: (160, [(5, 0.0, 0.40), (15, 1.2, 0.40), (25, 2.0, 0.40)], [], T_(pendiente=0.0015, base=0.8), "Zanja G", "B2", 8),
    8: (220, [(5, 0.0, 0.35), (16, 1.4, 0.35)], [6, 7], T_(pendiente=0.001, base=1.2), "Canal H", "B3", 9),
    9: (250, [(5, 0.0, 0.50), (13, 1.0, 0.50)], [5, 8],
        SeccionSpec("R", 2, 0.015, pendiente=0.001, base=1.0, h1=1.2), "Conducto I", "C1", 11),
    10: (140, [(5, 0.0, 0.60), (12, 0.7, 0.60)], [], C_(pendiente=0.005), "Calle J", "C2", 11),
    11: (300, [(5, 0.0, 0.40), (22, 3.0, 0.40)], [9, 10], T_(pendiente=0.0008, base=2.5), "Canal K", "C3", 12),
    12: (100, [(5, 0.0, 0.40), (10, 0.5, 0.40)], [11], T_(pendiente=0.0008, base=3.0), "Canal L", "C4", None),
}


def _escribir(nombre: str, lineas: list[str]) -> None:
    (DESTINO / nombre).write_bytes(("\r\n".join(lineas) + "\r\n").encode(legacy.CODIFICACION))


def _curva(factor: float) -> np.ndarray:
    d = np.arange(1, DLLV + 1, dtype=float)
    return np.round((A * d**B - C) * factor, 2)


def obra_inventada() -> Obra:
    obra = Obra(nombre=NOMBRE, parametros=Parametros(duracion_lluvia=DLLV))
    obra.fijar_curvas([CurvaIDF.desde_tabla(_curva(1.0), nombre="R=2")])
    for nid, (lng, iso, ant, sec, cond, cuenca, aguas_abajo) in RED.items():
        obra.agregar(Nodo(nid, float(lng), [Isocrona(t, a, c) for t, a, c in iso], list(ant), sec,
                          conducto=cond, cuenca=cuenca, tramo=f"{nid}-{aguas_abajo or 'desc.'}"))
    return obra


def _linea_prt(r) -> str:
    h = r.hidraulica
    return (f"{round(r.q_max, 2):7.2f}{r.t_q_max:4d}{RED[r.id][0]:8.2f}{h.pendiente:9.5f}{h.n:7.4f}"
            f"{'*' if h.presion else ' '}{h.tipo}{h.nc:4d}{h.dimension:7.2f}{(h.h1 or 0):7.2f}{h.velocidad:7.2f}"
            f"{h.tirante:8.2f}{r.q_sumidero:9.2f}{h.phi:9.6f}{h.talud:6.2f}")


def _resultados(obra: Obra):
    obra.parametros.redondeo_legacy = True
    return hidrograma.calcular(obra)


def main() -> None:
    DESTINO.mkdir(exist_ok=True)
    obra = obra_inventada()

    # Datos de entrada, con los anchos fijos del Fortran
    _escribir("DATOS", [f"{lng:8.2f}" + "".join(f"{t:3d}{a:7.2f}{c:7.2f}" for t, a, c in iso)
                        for lng, iso, *_ in RED.values()])
    _escribir("MTR", ["".join(f"{x:4d}" for x in [nid] + RED[nid][2]) for nid in RED])
    tramos = {nid: f"{nid}-{abajo or 'desc.'}" for nid, (*_, abajo) in RED.items()}
    _escribir("IZQ", [f"{cond:<15} {cuenca:<5} {tramos[nid]:<8}"
                      for nid, (_, _, _, _, cond, cuenca, _) in RED.items()])
    _escribir("TTL", [NOMBRE, f"I = {A:g} x d^{B:g} - {C:g}", "(lluvia inventada)", " 1"])
    for rr, factor in RECURRENCIAS.items():
        _escribir(f"LLUVIA{rr}", [f"{i:10.2f}{d:10.2f}" for d, i in enumerate(_curva(factor), start=1)])
    # Archivos de control: rutas de DOS, con mayúsculas distintas a las de los archivos a propósito
    _escribir("D", [r"c:\1\Datos", r"c:\1\Prt", r"c:\1\Lluvia02", r"c:\1\Tmp", r"c:\1\Mtr"])
    _escribir("S", [r"c:\1\ttl", r"c:\1\izq", r"c:\1\prt", r"c:\1\Datos"])

    # Resultados: primero con las secciones de diseño, después releyendo los conductos del PRT
    # (como hace el importador), así PRT y TMP corresponden exactamente a lo que se lee.
    res = _resultados(obra)
    _escribir("PRT", [_linea_prt(res[nid]) for nid in RED])
    leida = legacy.obra_desde_archivos(DESTINO / "DATOS", mtr=DESTINO / "MTR", lluvia=DESTINO / "LLUVIA02",
                                       izq=DESTINO / "IZQ", ttl=DESTINO / "TTL", prt=DESTINO / "PRT")
    res = _resultados(leida)
    _escribir("PRT", [_linea_prt(res[nid]) for nid in RED])
    _escribir("TMP", [f"{nid:3d}{res[nid].tr:3d}{res[nid].dif:6.2f}{res[nid].q_max:8.2f}"
                      + "".join(f"{x:8.2f}" for x in res[nid].ac[:DLLV]) for nid in RED])
    print(f"{len(RED)} nodos escritos en {DESTINO}")


if __name__ == "__main__":
    main()
