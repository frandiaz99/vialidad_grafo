"""Método racional por hidrogramas (isócronas): port de RCNL11/RCNL12.FOR.

Para cada nodo, en orden de aguas arriba hacia aguas abajo:

1. Arma AC(t) = C * A(t) de su subcuenca propia, minuto a minuto
   (t = 1..DLLV), interpolando las isócronas.
2. Suma el AC de cada nodo anterior desplazado en su tiempo de retardo TR:
   AC(t) += AC_anterior(t - TR_anterior).
3. Q(t) = AC(t) * I(t) / 360 y toma el máximo sobre t: Qmáx y T(Qmáx).
   Nunca es menor que el mayor Qmáx de los anteriores.
4. Dimensiona el conducto para Qmáx y obtiene la velocidad V.
5. Retardo del tramo: TR = redondeo((L/V + SDIF)/60) minutos. La diferencia de
   redondeo (DIF, en segundos) del anterior de mayor caudal se arrastra (SDIF).
6. Caudal del sumidero: máximo de C*A(t)*I(t) de la subcuenca propia, en l/s.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from .constantes import CONV_LS, CONV_M3S
from .hidraulica import ErrorHidraulico, ResultadoHidraulico, dimensionar
from .modelo import MODO_TV_CONSTANTE, Nodo, Obra
from .red import orden_de_calculo


@dataclass
class ResultadoNodo:
    id: int
    q_max: float  # m3/s para dimensionar el conducto (QTMX)
    t_q_max: int  # min, duración crítica (MIX)
    ac: np.ndarray  # C*A acumulado (ha) por minuto, índice t-1
    q: np.ndarray  # Q(t) m3/s
    tr: int = 0  # retardo del tramo, min
    origen_tv: str = ""  # de dónde sale el retardo: "Tv fijo", "V fija", "L/V" o "constante"
    dif: float = 0.0  # resto del redondeo del retardo, s
    sdif: float = 0.0  # resto arrastrado desde aguas arriba, s
    q_sumidero: float = 0.0  # l/s, sólo subcuenca propia
    area_acumulada: float = 0.0  # ha
    hidraulica: ResultadoHidraulico | None = None
    avisos: list[str] = field(default_factory=list)


def ac_propio(nodo: Nodo, intensidad: np.ndarray, dllv: int, real4: bool = False) -> tuple[np.ndarray, float]:
    """AC(t) de la subcuenca propia y QMX (máx. de AC*I, sin dividir por 360).

    Con ``real4`` cada valor se guarda en precisión simple, como las variables REAL del Fortran."""
    r4 = np.float32 if real4 else float
    ac = np.zeros(dllv, dtype=np.float32 if real4 else float)
    puntos = []
    for p in nodo.isocronas:
        if p.t <= 0:
            break  # el original corta en el primer T = 0
        puntos.append((int(p.t), float(r4(p.area)), float(r4(p.c))))
    if not puntos:
        return ac, 0.0
    if puntos[0][0] != 1:
        puntos.insert(0, (1, 0.0, 0.0))
    if len(puntos) == 1:  # un único punto en t = 1: área total desde el inicio
        _, a, c = puntos[0]
        ac[:] = a * c
        return ac, a * c * intensidad[0]
    qmx = 0.0
    for (t1, a1, _), (t2, a2, c) in zip(puntos, puntos[1:]):
        for t in range(t1, t2 + 1):
            if t > dllv:
                return ac, qmx
            a = a2 if t2 == t1 else (a2 - a1) / (t2 - t1) * (t - t1) + a1
            ac[t - 1] = a * c
            qmx = max(qmx, float(r4(float(ac[t - 1]) * intensidad[t - 1])))
            if t >= dllv:
                return ac, qmx
    ac[t2:] = ac[t2 - 1]
    return ac, qmx


def calcular(obra: Obra) -> dict[int, ResultadoNodo]:
    par = obra.parametros
    dllv = par.duracion_lluvia
    if obra.lluvia is None:
        raise ValueError("La obra no tiene curva de lluvia")
    if obra.lluvia.duracion_max < dllv:
        raise ValueError(f"La curva de lluvia tiene {obra.lluvia.duracion_max} min y se pidieron {dllv}")
    legacy = par.redondeo_legacy
    # En modo legacy se emula el REAL*4 del Fortran: los valores se guardan en precisión simple
    # (un 0,095 queda 0,0949999 y el archivo TMP lo graba como 0,09).
    tipo = np.float32 if legacy else float
    intensidad = np.asarray(obra.lluvia.valores[:dllv], dtype=tipo)

    res: dict[int, ResultadoNodo] = {}
    guardado: dict[int, tuple[np.ndarray, float]] = {}  # lo que el original escribía en TMP

    for nid in orden_de_calculo(obra):
        nodo = obra.nodos[nid]
        ac, qmx = ac_propio(nodo, intensidad, dllv, real4=legacy)
        area = nodo.area_propia

        qtm, dif_sel = 0.0, 0.0
        for p in nodo.anteriores:
            rp = res[p]
            aux, q_guardado = guardado[p]
            if q_guardado > qtm:
                dif_sel = rp.dif
                qtm = q_guardado
            tr = rp.tr
            if tr < dllv:
                ac[tr:] += aux[: dllv - tr]
            area += rp.area_acumulada
        sdif = dif_sel

        q = (ac.astype(float) * intensidad / CONV_M3S).astype(tipo)
        mix = int(np.argmax(q)) + 1 if q.max() > 0 else 0
        qtmx = float(q.max()) if q.size else 0.0
        if qtmx < qtm:
            qtmx = qtm

        r = ResultadoNodo(id=nid, q_max=qtmx, t_q_max=mix, ac=ac, q=q, sdif=sdif,
                          q_sumidero=qmx / CONV_LS, area_acumulada=area, avisos=list(nodo.avisos))

        v = 0.0
        if qtmx > 0:
            try:
                r.hidraulica = dimensionar(qtmx, nodo.seccion)
                v = r.hidraulica.velocidad
            except ErrorHidraulico as e:
                r.avisos.append(f"Hidráulica: {e}")

        # Tiempo de viaje: Tv fijo del tramo > V fija del tramo > modo de la obra
        if nodo.tv_fijo is not None:
            r.tr, r.dif, r.origen_tv = int(nodo.tv_fijo), 0.0, "Tv fijo"
        elif par.modo_tv == MODO_TV_CONSTANTE and not nodo.v_fija:
            r.tr, r.dif, r.origen_tv = int(par.tv_constante), 0.0, "constante"
        else:
            v_viaje = nodo.v_fija or v
            r.origen_tv = "V fija" if nodo.v_fija else "L/V"
            if v_viaje > 0:
                trr = (nodo.longitud / v_viaje + sdif) / 60.0
                r.tr = int(trr + 0.5)  # INT de Fortran: trunca hacia cero
                r.dif = (trr - r.tr) * 60.0
            else:
                r.tr, r.dif = 0, 0.0
                if qtmx > 0:
                    r.avisos.append("Sin velocidad: se toma retardo 0")

        if legacy:
            guardado[nid] = (_redondeo_fortran(ac).astype(np.float32), float(_redondeo_fortran(qtmx)))
            r.dif = float(_redondeo_fortran(r.dif))
        else:
            guardado[nid] = (ac, qtmx)
        res[nid] = r
    return res


def avisos_generales(res: dict[int, ResultadoNodo]) -> list[str]:
    """Avisos que afectan a toda la obra (se muestran arriba de los resultados)."""
    sin_v = [nid for nid, r in res.items() if r.tr == 0 and r.q_max > 0 and r.origen_tv in ("L/V", "V fija")
             and (r.hidraulica is None or r.hidraulica.velocidad <= 0)]
    if not sin_v:
        return []
    lista = ", ".join(map(str, sin_v[:15])) + (" …" if len(sin_v) > 15 else "")
    return [f"ATENCIÓN: {len(sin_v)} de {len(res)} tramos no tienen conducto calculable (nodos {lista}). Sin velocidad el "
            "retardo queda en 0 min: el agua llega instantáneamente aguas abajo y los caudales salen MAYORES que los "
            "reales. Cargá el conducto (tipo, n, pendiente o D/B), una V fija o un Tv fijo en esos nodos; si la obra "
            "viene del sistema antiguo, importá también el archivo PRT."]


def _redondeo_fortran(x):
    """Redondeo a 2 decimales como la edición F8.2 de Fortran (mitad lejos del cero)."""
    x = np.asarray(x, dtype=float)
    r = np.sign(x) * np.floor(np.abs(x) * 100 + 0.5) / 100
    # El compilador original escribe 0.00 cuando el valor es menor que 0.01 (p. ej. 0.008 -> 0.00)
    return np.where(np.abs(x) < 0.01, 0.0, r)
