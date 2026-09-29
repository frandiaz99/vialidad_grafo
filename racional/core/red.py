"""Red de drenaje: validación y orden de cálculo (de aguas arriba hacia aguas abajo).

El original exigía que MTR viniera ordenado y con nodos numerados en forma
contigua, y admitía como máximo 3 nodos anteriores. Acá no hay esos límites.
"""

from __future__ import annotations

from .modelo import Obra


class ErrorRed(ValueError):
    pass


def validar(obra: Obra) -> list[str]:
    """Devuelve una lista de problemas (vacía si la red es válida)."""
    problemas = []
    for nodo in obra.nodos.values():
        for p in nodo.anteriores:
            if p not in obra.nodos:
                problemas.append(f"El nodo {nodo.id} recibe del nodo {p}, que no existe")
            if p == nodo.id:
                problemas.append(f"El nodo {nodo.id} se recibe a sí mismo")
    receptores: dict[int, list[int]] = {}
    for nodo in obra.nodos.values():
        for p in nodo.anteriores:
            receptores.setdefault(p, []).append(nodo.id)
    for p, rs in receptores.items():
        if len(rs) > 1:
            problemas.append(f"El nodo {p} descarga en más de un nodo: {sorted(rs)}")
    try:
        orden_de_calculo(obra)
    except ErrorRed as e:
        problemas.append(str(e))
    return problemas


def orden_de_calculo(obra: Obra) -> list[int]:
    """Orden topológico estable: respeta el orden de carga cuando es posible."""
    pendientes = {nid: [p for p in n.anteriores if p in obra.nodos] for nid, n in obra.nodos.items()}
    orden: list[int] = []
    hechos: set[int] = set()
    restantes = list(obra.nodos)
    while restantes:
        avance = False
        siguiente = []
        for nid in restantes:
            if all(p in hechos for p in pendientes[nid]):
                orden.append(nid)
                hechos.add(nid)
                avance = True
            else:
                siguiente.append(nid)
        if not avance:
            raise ErrorRed(f"La red tiene un ciclo entre los nodos {sorted(siguiente)}")
        restantes = siguiente
    return orden


def aguas_abajo(obra: Obra) -> dict[int, int]:
    """nodo -> nodo al que descarga."""
    return {p: n.id for n in obra.nodos.values() for p in n.anteriores}
