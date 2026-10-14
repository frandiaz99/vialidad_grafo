"""Conversión Obra <-> dict (JSON) para la interfaz web."""

from __future__ import annotations

import numpy as np

from ..core.hidraulica import SeccionSpec
from ..core.lluvia import CurvaIDF, texto_formula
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
            "seleccion": ll.nombre,
            "curvas": [
                # texto de la ecuación solo si lo escribió el usuario (el automático se recalcula con a, b, c)
                {"nombre": c.nombre,
                 "formula": "" if c.coeficientes and c.formula == texto_formula(*c.coeficientes) else c.formula,
                 "coeficientes": list(c.coeficientes) if c.coeficientes else None,
                 "valores": [] if c.coeficientes else [round(float(x), 5) for x in c.valores]}
                for c in (obra.curvas_lluvia or [ll])
            ],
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
                "v_fija": n.v_fija, "tv_fijo": n.tv_fijo,
            }
            for n in obra.nodos.values()
        ],
        # valores por defecto usados al leer el archivo (se muestran al cargar)
        "avisos_carga": list(obra.avisos) + [f"Nodo {n.id}: {a}" for n in obra.nodos.values() for a in n.avisos],
    }


def _f(v, defecto=None):
    if v in (None, ""):
        return defecto
    return float(str(v).replace(",", "."))


# Parámetros de obra: clave -> (valor por defecto, texto del aviso si falta)
_DEFECTOS_OBRA = {
    "modo_tv": ("L/V", "Tiempo de viaje", "L/V (velocidad del conducto)"),
    "duracion_lluvia": (240, "Duración máxima de lluvia", "240 min"),
    "t_inicio": (5, "Tiempo de entrada por defecto", "5 min"),
    "diametro_min": (0.0, "Diámetro mínimo", "0 (sin diámetro mínimo)"),
    "paso_comercial": (0.1, "Paso de diámetros comerciales", "0,10 m"),
}


def obra_desde_dict(d: dict) -> Obra:
    p = dict(d.get("parametros") or {})
    avisos = []
    for clave, (defecto, titulo, texto) in _DEFECTOS_OBRA.items():
        if p.get(clave) in (None, ""):
            p[clave] = defecto
            avisos.append(f"Obra: '{titulo}' vacío, se usó {texto}")
    if p["modo_tv"] == "constante" and p.get("tv_constante") in (None, ""):
        p["tv_constante"] = 3
        avisos.append("Obra: 'Tv constante' vacío, se usó 3 min")
    par = Parametros(
        duracion_lluvia=int(_f(p["duracion_lluvia"])), modo_tv=p["modo_tv"],
        tv_constante=int(_f(p.get("tv_constante"), 3)), t_inicio=int(_f(p["t_inicio"])),
    )
    obra = Obra(nombre=d.get("nombre") or "", parametros=par, avisos=avisos)
    ll = d.get("lluvia") or {}
    # formato actual: {curvas: [...], seleccion}; formato anterior: una sola curva
    curvas = []
    for c in ll.get("curvas") or ([ll] if ll else []):
        coef = c.get("coeficientes")
        if coef and all(x not in (None, "") for x in coef[:2]):
            a, b, cc = (_f(x, 0.0) for x in (list(coef) + [0])[:3])
            curva = CurvaIDF.desde_formula(a, b, cc, duracion_max=par.duracion_lluvia, nombre=c.get("nombre") or "Fórmula")
            if (c.get("formula") or "").strip():  # texto escrito por el usuario para las planillas
                curva.formula = c["formula"].strip()
            curvas.append(curva)
        elif c.get("valores"):
            curvas.append(CurvaIDF.desde_tabla(np.array(c["valores"], dtype=float), nombre=c.get("nombre") or "",
                                               formula=c.get("formula", "")))
    if curvas:
        obra.fijar_curvas(curvas, ll.get("seleccion"))
    dmin, paso = _f(p["diametro_min"]), _f(p["paso_comercial"])
    for n in d.get("nodos", []):
        s = n.get("seccion") or {}
        avisos_nodo = []
        tipo = (s.get("tipo") or "").upper()
        if not tipo:
            tipo = "C"
            avisos_nodo.append("Tipo vacío, se usó C (circular)")
        nc, manning = _f(s.get("nc")), _f(s.get("n"))
        if nc is None:
            nc = 1
            avisos_nodo.append("N° de conductos vacío, se usó 1")
        if manning is None:
            manning = 0.013
            avisos_nodo.append("n de Manning vacío, se usó 0,013")
        isocronas = []
        for t, a, c in n.get("isocronas") or []:
            area, coef_c = _f(a, 0.0), _f(c)
            if coef_c is None:
                coef_c = 0.0
                if area and "C vacío: la subcuenca no aporta caudal" not in avisos_nodo:
                    avisos_nodo.append("C vacío: la subcuenca no aporta caudal")
            isocronas.append(Isocrona(int(t), area, coef_c))
        talud = _f(s.get("talud"))
        pend = _f(s.get("pendiente"))
        tv_fijo = _f(n.get("tv_fijo"))
        seccion = SeccionSpec(
            tipo=tipo, nc=int(nc), n=manning,
            pendiente=pend / 1000 if pend else None, diametro=_f(s.get("diametro")) or None,
            base=_f(s.get("base")) or None, tirante=_f(s.get("tirante")) or None,
            talud=(talud or None) if tipo == "T" else talud, presion=bool(s.get("presion")),
            diametro_min=dmin, paso_comercial=paso, h1=_f(s.get("h1")),
        )
        obra.agregar(Nodo(
            id=int(n["id"]), longitud=_f(n.get("longitud"), 0.0),
            isocronas=isocronas,
            anteriores=[int(x) for x in n.get("anteriores") or []], seccion=seccion,
            conducto=n.get("conducto") or "", cuenca=n.get("cuenca") or "", tramo=n.get("tramo") or "",
            v_fija=_f(n.get("v_fija")) or None, tv_fijo=int(round(tv_fijo)) if tv_fijo is not None else None,
            avisos=avisos_nodo,
        ))
    return obra


def resultados_a_dict(obra: Obra, res_h: dict) -> dict:
    from ..core.hidrograma import avisos_generales
    from ..core.red import orden_de_calculo

    def hid(h):
        if h is None:
            return None
        return {"tipo": h.tipo, "nc": h.nc, "n": h.n, "h1": h.h1, "dimension": round(h.dimension, 4), "tirante": round(h.tirante, 4),
                "velocidad": round(h.velocidad, 4), "pendiente": round(h.pendiente * 1000, 4),
                "talud": round(h.talud, 4), "presion": h.presion, "incognita": h.incognita,
                "phi": round(h.phi, 6)}

    out = []
    for nid in orden_de_calculo(obra):
        r = res_h[nid]
        fila = {
            "id": nid, "q_max": round(r.q_max, 5), "t_q_max": r.t_q_max, "tr": r.tr, "origen_tv": r.origen_tv,
            "tc_propio": obra.nodos[nid].tc_propio, "c_propio": obra.nodos[nid].c_propio,
            "area_propia": round(obra.nodos[nid].area_propia, 4),
            "longitud": obra.nodos[nid].longitud,
            "q_sumidero": round(r.q_sumidero, 3), "area": round(r.area_acumulada, 4),
            "hidraulica": hid(r.hidraulica), "avisos": r.avisos,
            "q": [round(float(x), 5) for x in r.q],
        }
        out.append(fila)
    return {"nodos": out, "avisos_obra": list(obra.avisos) + avisos_generales(res_h), "lluvia": obra.lluvia.nombre, "intensidad": [round(float(x), 3) for x in obra.lluvia.valores[: obra.parametros.duracion_lluvia]]}
