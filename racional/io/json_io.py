"""Conversión Obra <-> dict (JSON) para la interfaz web."""

from __future__ import annotations

import numpy as np

from ..core.hidraulica import SeccionSpec
from ..core.lluvia import CurvaIDF
from ..core.modelo import Isocrona, Nodo, Obra, Parametros


def _o(v):
    return None if v in (None, "") else v


def obra_a_dict(obra: Obra) -> dict:
    ll = obra.lluvia
    par = obra.parametros
    seccion0 = next(iter(obra.nodos.values())).seccion if obra.nodos else SeccionSpec()
    return {
        "nombre": obra.nombre,
        "parametros": {
            "duracion_lluvia": par.duracion_lluvia, "modo_tv": par.modo_tv, "tv_constante": par.tv_constante,
            "t_inicio": par.t_inicio, "diametro_min": seccion0.diametro_min,
            "paso_comercial": seccion0.paso_comercial,
        },
        "lluvia": None if ll is None else {
            "nombre": ll.nombre, "formula": ll.formula,
            "coeficientes": list(ll.coeficientes) if ll.coeficientes else None,
            "valores": [round(float(x), 5) for x in ll.valores],
        },
        "nodos": [
            {
                "id": n.id, "conducto": n.conducto, "cuenca": n.cuenca, "tramo": n.tramo,
                "longitud": n.longitud, "anteriores": list(n.anteriores),
                "isocronas": [[p.t, p.area, p.c] for p in n.isocronas],
                "seccion": {
                    "tipo": n.seccion.tipo, "nc": n.seccion.nc, "n": n.seccion.n,
                    "pendiente": round(n.seccion.pendiente * 1000, 6) if n.seccion.pendiente else None,
                    "diametro": n.seccion.diametro or None, "base": n.seccion.base or None,
                    "tirante": n.seccion.tirante or None, "talud": n.seccion.talud,
                    "presion": n.seccion.presion, "h1": n.seccion.h1,
                },
            }
            for n in obra.nodos.values()
        ],
    }


def _f(v, defecto=None):
    if v in (None, ""):
        return defecto
    return float(str(v).replace(",", "."))


def obra_desde_dict(d: dict) -> Obra:
    p = d.get("parametros") or {}
    par = Parametros(
        duracion_lluvia=int(_f(p.get("duracion_lluvia"), 240)), modo_tv=p.get("modo_tv") or "L/V",
        tv_constante=int(_f(p.get("tv_constante"), 3)), t_inicio=int(_f(p.get("t_inicio"), 5)),
    )
    obra = Obra(nombre=d.get("nombre") or "", parametros=par)
    ll = d.get("lluvia") or {}
    coef = ll.get("coeficientes")
    if coef and all(x not in (None, "") for x in coef[:2]):
        a, b, c = (_f(x, 0.0) for x in (list(coef) + [0])[:3])
        obra.lluvia = CurvaIDF.desde_formula(a, b, c, duracion_max=par.duracion_lluvia, nombre=ll.get("nombre", ""))
    elif ll.get("valores"):
        obra.lluvia = CurvaIDF.desde_tabla(np.array(ll["valores"], dtype=float), nombre=ll.get("nombre", ""),
                                           formula=ll.get("formula", ""))
    dmin, paso = _f(p.get("diametro_min"), 0.0), _f(p.get("paso_comercial"), 0.1)
    for n in d.get("nodos", []):
        s = n.get("seccion") or {}
        tipo = (s.get("tipo") or "C").upper()
        talud = _f(s.get("talud"))
        pend = _f(s.get("pendiente"))
        seccion = SeccionSpec(
            tipo=tipo, nc=int(_f(s.get("nc"), 1)), n=_f(s.get("n"), 0.013),
            pendiente=pend / 1000 if pend else None, diametro=_f(s.get("diametro")) or None,
            base=_f(s.get("base")) or None, tirante=_f(s.get("tirante")) or None,
            talud=(talud or None) if tipo == "T" else talud, presion=bool(s.get("presion")),
            diametro_min=dmin, paso_comercial=paso, h1=_f(s.get("h1")),
        )
        obra.agregar(Nodo(
            id=int(n["id"]), longitud=_f(n.get("longitud"), 0.0),
            isocronas=[Isocrona(int(t), _f(a, 0.0), _f(c, 0.0)) for t, a, c in n.get("isocronas") or []],
            anteriores=[int(x) for x in n.get("anteriores") or []], seccion=seccion,
            conducto=n.get("conducto") or "", cuenca=n.get("cuenca") or "", tramo=n.get("tramo") or "",
        ))
    return obra


def resultados_a_dict(obra: Obra, res_h: dict, res_c: dict | None) -> dict:
    from ..core.red import orden_de_calculo

    def hid(h):
        if h is None:
            return None
        return {"tipo": h.tipo, "nc": h.nc, "dimension": round(h.dimension, 4), "tirante": round(h.tirante, 4),
                "velocidad": round(h.velocidad, 4), "pendiente": round(h.pendiente * 1000, 4),
                "talud": round(h.talud, 4), "presion": h.presion, "incognita": h.incognita,
                "phi": round(h.phi, 6)}

    out = []
    for nid in orden_de_calculo(obra):
        r = res_h[nid]
        fila = {
            "id": nid, "q_max": round(r.q_max, 5), "t_q_max": r.t_q_max, "tr": r.tr,
            "q_sumidero": round(r.q_sumidero, 3), "area": round(r.area_acumulada, 4),
            "hidraulica": hid(r.hidraulica), "avisos": r.avisos,
            "q": [round(float(x), 5) for x in r.q],
        }
        if res_c is not None:
            c = res_c[nid]
            fila["clasico"] = {"q": round(c.q, 5), "tc": c.tc, "intensidad": round(c.intensidad, 3),
                               "area": round(c.area, 4), "c_eq": round(c.c_equivalente, 4), "tv": c.tv,
                               "hidraulica": hid(c.hidraulica), "avisos": c.avisos}
        out.append(fila)
    return {"nodos": out, "intensidad": [round(float(x), 3) for x in obra.lluvia.valores[: obra.parametros.duracion_lluvia]]}
