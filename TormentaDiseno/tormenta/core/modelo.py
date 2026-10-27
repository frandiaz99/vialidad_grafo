"""Datos de un cálculo completo (cuenca, lluvia, duración e intervalo) y su paso a/desde JSON."""

from __future__ import annotations

from dataclasses import dataclass, field

from . import tc, tormenta
from .lluvia import TABLA_INICIAL, Parametros


@dataclass
class Calculo:
    cuenca: tc.Cuenca
    lluvia: list[Parametros]
    recurrencias: list[float]
    intervalo_min: float | None = None
    duracion_h: float | None = None  # None: la sugerida (promedio de Tc redondeado hacia arriba)


@dataclass
class Resultado:
    tc: tc.ResultadoTc
    duracion_h: float
    tormentas: list[tormenta.Tormenta] = field(default_factory=list)
    avisos: list[str] = field(default_factory=list)


def vacio() -> Calculo:
    """Para empezar: sin datos de cuenca, solo la ecuación de la lluvia de la zona."""
    return Calculo(
        cuenca=tc.Cuenca("", None, None, None, None),
        lluvia=[Parametros(p.recurrencia, p.a, p.b, p.c) for p in TABLA_INICIAL],
        recurrencias=[],
    )


def ejemplo() -> Calculo:
    """Los datos de la planilla "TCpara Fran.xlsx"."""
    return Calculo(
        cuenca=tc.Cuenca("C1", 680, 3500, 33.75, 31.25),
        lluvia=[Parametros(p.recurrencia, p.a, p.b, p.c) for p in TABLA_INICIAL],
        recurrencias=[5, 10, 50],
        intervalo_min=10,
        duracion_h=4,
    )


def calcular(c: Calculo) -> Resultado:
    r_tc = tc.calcular(c.cuenca)
    duracion_h = c.duracion_h if c.duracion_h else r_tc.sugerido
    avisos = []
    if duracion_h < r_tc.promedio:
        avisos.append(f"La duración adoptada ({duracion_h:g} h) es menor que el Tc promedio ({r_tc.promedio:.2f} h)")
    duracion_min = duracion_h * 60
    tormentas = []
    if not c.recurrencias:
        return Resultado(r_tc, duracion_h, tormentas, avisos)
    if not c.intervalo_min:
        avisos.append("Falta el intervalo Δt para armar la tormenta de diseño")
        return Resultado(r_tc, duracion_h, tormentas, avisos)
    if abs(duracion_min / c.intervalo_min - round(duracion_min / c.intervalo_min)) > 1e-9:
        avisos.append(f"El intervalo de {c.intervalo_min:g} min no divide la duración de {duracion_min:g} min: "
                      "el último bloque es más corto")
    por_r = {p.recurrencia: p for p in c.lluvia}
    for r in c.recurrencias:
        if r not in por_r:
            raise ValueError(f"No hay parámetros de lluvia para R = {r:g} años")
        tormentas.append(tormenta.calcular(por_r[r], duracion_min, c.intervalo_min))
    return Resultado(r_tc, duracion_h, tormentas, avisos)


def _num(valor, nombre: str) -> float:
    try:
        return float(valor)
    except (TypeError, ValueError):
        raise ValueError(f"Falta o no es un número: {nombre}") from None


def calculo_desde_dict(d: dict) -> Calculo:
    cu = d.get("cuenca") or {}
    filas = [p for p in d.get("lluvia") or [] if any(p.get(k) not in (None, "") for k in ("recurrencia", "a", "b", "c"))]
    lluvia = [Parametros(_num(p.get("recurrencia"), "recurrencia"), _num(p.get("a"), "A"),
                         _num(p.get("b"), "B"), _num(p.get("c"), "C")) for p in filas]
    return Calculo(
        cuenca=tc.Cuenca(
            str(cu.get("nombre") or ""),
            _num(cu.get("area_ha"), "Área"),
            _num(cu.get("lc_m"), "Longitud del cauce"),
            _num(cu.get("cota_superior"), "Cota superior"),
            _num(cu.get("cota_descarga"), "Cota de descarga"),
        ),
        lluvia=lluvia,
        recurrencias=[_num(r, "recurrencia") for r in d.get("recurrencias") or []],
        intervalo_min=None if d.get("intervalo_min") in (None, "") else _num(d.get("intervalo_min"), "Intervalo"),
        duracion_h=None if d.get("duracion_h") in (None, "") else _num(d.get("duracion_h"), "Duración"),
    )


def calculo_a_dict(c: Calculo) -> dict:
    cu = c.cuenca
    return {
        "cuenca": {"nombre": cu.nombre, "area_ha": cu.area_ha, "lc_m": cu.lc_m,
                   "cota_superior": cu.cota_superior, "cota_descarga": cu.cota_descarga},
        "lluvia": [{"recurrencia": p.recurrencia, "a": p.a, "b": p.b, "c": p.c} for p in c.lluvia],
        "recurrencias": c.recurrencias,
        "intervalo_min": c.intervalo_min,
        "duracion_h": c.duracion_h,
    }


def resultado_a_dict(c: Calculo, r: Resultado) -> dict:
    cu = c.cuenca
    return {
        "cuenca": {"area_km2": cu.area_km2, "lc_km": cu.lc_km, "desnivel": cu.desnivel, "pendiente": cu.pendiente},
        # lista y no dict: jsonify ordena las claves alfabéticamente
        "tc": {"metodos": [{"nombre": k, "valor": v} for k, v in r.tc.metodos.items()],"promedio": r.tc.promedio, "sugerido": r.tc.sugerido},
        "duracion_h": r.duracion_h,
        "avisos": r.avisos,
        "tormentas": [
            {"recurrencia": t.recurrencia, "a": t.parametros.a, "b": t.parametros.b, "c": t.parametros.c,
             "duracion": t.duracion, "intensidad": t.intensidad, "acumulada": t.acumulada,
             "parcial": t.parcial, "bloques": t.bloques}
            for t in r.tormentas
        ],
    }
