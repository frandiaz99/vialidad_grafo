"""Método racional clásico (el de Libro1.xlsx), para comparar con el de hidrogramas.

Por nodo:
    A   = área propia + áreas acumuladas de los nodos anteriores
    C·A = C propio · A propia + C·A acumulados de los anteriores
    Tc  = máx(Tc propio, Tc_anterior + Tv_anterior)
    Q   = C·A · I(Tc) / 360

Corrige tres errores de la planilla: usa los 3 (o más) anteriores, suma el Tv
del tramo del nodo anterior (no el del nodo actual) y pondera C por subcuenca.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

from .constantes import CONV_M3S
from .hidraulica import ErrorHidraulico, ResultadoHidraulico, dimensionar
from .modelo import MODO_TV_CONSTANTE, Obra
from .red import orden_de_calculo


@dataclass
class ResultadoClasico:
    id: int
    area: float  # ha acumuladas
    ca: float  # C·A acumulado
    tc: int  # min
    intensidad: float  # mm/h
    q: float  # m3/s
    tv: int = 0  # min, tiempo de viaje del tramo que sale del nodo
    origen_tv: str = ""
    hidraulica: ResultadoHidraulico | None = None
    avisos: list[str] = field(default_factory=list)

    @property
    def c_equivalente(self) -> float:
        return self.ca / self.area if self.area else 0.0


def calcular(obra: Obra) -> dict[int, ResultadoClasico]:
    par = obra.parametros
    res: dict[int, ResultadoClasico] = {}
    for nid in orden_de_calculo(obra):
        nodo = obra.nodos[nid]
        area = nodo.area_propia
        ca = area * nodo.c_propio
        tc = nodo.tc_propio
        for p in nodo.anteriores:
            rp = res[p]
            area += rp.area
            ca += rp.ca
            tc = max(tc, rp.tc + rp.tv)
        avisos = []
        if tc > obra.lluvia.duracion_max:
            avisos.append(f"Tc = {tc} min supera la curva de lluvia ({obra.lluvia.duracion_max} min)")
        i = obra.lluvia.intensidad(tc) if tc > 0 else 0.0
        q = ca * i / CONV_M3S
        r = ResultadoClasico(id=nid, area=area, ca=ca, tc=tc, intensidad=i, q=q, avisos=list(nodo.avisos) + avisos)
        v = 0.0
        if q > 0:
            try:
                r.hidraulica = dimensionar(q, nodo.seccion)
                v = r.hidraulica.velocidad
            except ErrorHidraulico as e:
                r.avisos.append(f"Hidráulica: {e}")
        # Tiempo de viaje: Tv fijo del tramo > V fija del tramo > modo de la obra
        if nodo.tv_fijo is not None:
            r.tv, r.origen_tv = int(nodo.tv_fijo), "Tv fijo"
        elif nodo.v_fija:
            r.tv, r.origen_tv = int(math.floor(nodo.longitud / nodo.v_fija / 60.0 + 0.5)), "V fija"
        elif par.modo_tv == MODO_TV_CONSTANTE:
            r.tv, r.origen_tv = int(par.tv_constante), "constante"
        elif v > 0:
            r.tv, r.origen_tv = int(math.floor(nodo.longitud / v / 60.0 + 0.5)), "L/V"
        res[nid] = r
    return res
