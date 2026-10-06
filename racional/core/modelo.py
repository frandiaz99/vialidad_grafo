"""Modelo de datos de una obra (equivale a un juego DATOS + MTR + LLUVIA + IZQ + TTL)."""

from __future__ import annotations

from dataclasses import dataclass, field

from .hidraulica import SeccionSpec
from .lluvia import CurvaIDF


@dataclass
class Isocrona:
    """Punto del diagrama área-tiempo de la subcuenca propia de un nodo.

    A los ``t`` minutos de lluvia aporta ``area`` ha con coeficiente ``c``.
    Entre puntos el área se interpola linealmente; después del último queda constante.
    """

    t: int  # min
    area: float  # ha
    c: float  # coeficiente de escorrentía


@dataclass
class Nodo:
    id: int
    longitud: float = 0.0  # m, largo del tramo que sale del nodo
    isocronas: list[Isocrona] = field(default_factory=list)
    anteriores: list[int] = field(default_factory=list)
    seccion: SeccionSpec = field(default_factory=SeccionSpec)
    conducto: str = ""  # rótulos (archivo IZQ)
    cuenca: str = ""
    tramo: str = ""
    v_fija: float | None = None  # m/s: si se carga, el tiempo de viaje es L / v_fija
    tv_fijo: int | None = None  # min: si se carga, es el tiempo de viaje del tramo (tiene prioridad)
    avisos: list[str] = field(default_factory=list)  # valores por defecto usados al leer los datos

    @property
    def area_propia(self) -> float:
        return max((p.area for p in self.isocronas), default=0.0)

    @property
    def tc_propio(self) -> int:
        """Minuto en que la subcuenca propia alcanza su área total (0 si no tiene área)."""
        if self.area_propia <= 0:
            return 0
        amax = self.area_propia
        return min(p.t for p in self.isocronas if p.area >= amax)

    @property
    def c_propio(self) -> float:
        """C del tramo que alcanza el área total."""
        if not self.isocronas:
            return 0.0
        amax = self.area_propia
        return next((p.c for p in self.isocronas if p.area >= amax), self.isocronas[-1].c)


MODO_TV_LV = "L/V"  # tiempo de viaje = longitud / velocidad (como el Fortran)
MODO_TV_CONSTANTE = "constante"


@dataclass
class Parametros:
    duracion_lluvia: int = 240  # min (DLLV)
    modo_tv: str = MODO_TV_LV
    tv_constante: int = 3  # min, usado si modo_tv == "constante"
    # Cálculo idéntico a RACIONAL.EXE: precisión simple (REAL*4) y valores pasados aguas abajo
    # redondeados a 2 decimales, como los guardaba el archivo TMP.
    redondeo_legacy: bool = True
    t_inicio: int = 5  # min, tiempo de entrada por defecto al cargar solo Tc/A/C


@dataclass
class Obra:
    nombre: str = ""
    nodos: dict[int, Nodo] = field(default_factory=dict)
    lluvia: CurvaIDF | None = None
    parametros: Parametros = field(default_factory=Parametros)
    avisos: list[str] = field(default_factory=list)  # parámetros de obra completados por defecto
    # Todas las curvas de lluvia de la obra (una por recurrencia); ``lluvia`` es la seleccionada
    curvas_lluvia: list[CurvaIDF] = field(default_factory=list)

    def agregar(self, nodo: Nodo) -> None:
        self.nodos[nodo.id] = nodo

    def fijar_curvas(self, curvas: list[CurvaIDF], seleccion: str | None = None) -> None:
        """Guarda las curvas (con nombres únicos) y selecciona una por nombre o recurrencia."""
        usados: set[str] = set()
        for k, c in enumerate(curvas, start=1):
            base = c.nombre or f"Curva {k}"
            nombre, n = base, 2
            while nombre in usados:
                nombre, n = f"{base} ({n})", n + 1
            c.nombre = nombre
            usados.add(nombre)
        self.curvas_lluvia = list(curvas)
        self.lluvia = buscar_curva(self.curvas_lluvia, seleccion) if seleccion else (curvas[0] if curvas else None)
        if self.lluvia is None and curvas:
            raise ValueError(f"No hay una curva de lluvia '{seleccion}'. Disponibles: "
                             + ", ".join(c.nombre for c in curvas))


def _clave(texto: str) -> str:
    return "".join(ch for ch in str(texto).lower() if ch.isalnum())


def buscar_curva(curvas: list[CurvaIDF], buscado) -> CurvaIDF | None:
    """Por nombre exacto (sin mayúsculas ni signos) o, si no, por el número de la recurrencia
    ("10", "R=10", "R = 10 años" encuentran la curva "R=10")."""
    import re

    b = _clave(buscado)
    for c in curvas:
        if _clave(c.nombre) == b:
            return c
    num = re.findall(r"\d+", str(buscado))
    if num:
        for c in curvas:
            if re.findall(r"\d+", c.nombre)[:1] == num[:1]:
                return c
    return None
