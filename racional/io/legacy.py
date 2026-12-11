"""Lectura de los archivos de texto de ancho fijo del sistema Fortran original.

Archivo   Formato Fortran                                   Contenido
--------  ------------------------------------------------  ---------------------------------
D         (A80) x 5                                         rutas: DATOS, PRT, LLUVIA, TMP, MTR
S         (A80) x 4                                         rutas: TTL, IZQ, PRT, DATOS
DATOS     F8.2, 5(I3, F7.2, F7.2)                           L, isócronas (T, A, C)
MTR       10I4                                              nodo, anteriores
LLUVIAxx  2F10.2                                            I(d), d = 1..N
IZQ       15A1, 1X, 5A1, 1X, 8A1                            conducto, cuenca, tramo
TTL       80A1 x 3, I2                                      obra, fórmula (2 líneas), página
PRT       F7.2,I4,F8.2,F9.5,F7.4,A1,A1,I4,3F7.2,F8.2,       resultados por nodo
          F9.2,F9.6,F6.2
TMP       2I3, F6.2, F8.2, 240F8.2                          nodo, TR, DIF, Qmáx, AC(t)
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from ..core.hidraulica import SeccionSpec
from ..core.lluvia import CurvaIDF
from ..core.modelo import Isocrona, Nodo, Obra, Parametros

CODIFICACION = "cp437"


def _lineas(path: str | Path) -> list[str]:
    texto = Path(path).read_bytes().decode(CODIFICACION).replace("\x1a", "")  # Ctrl-Z = fin de archivo DOS
    return [linea.rstrip("\r\n") for linea in texto.splitlines()]


def _campos(linea: str, anchos: list[int]) -> list[str]:
    out, pos = [], 0
    for a in anchos:
        out.append(linea[pos : pos + a])
        pos += a
    return out


def _f(s: str) -> float:
    s = s.strip()
    return float(s) if s else 0.0


def _i(s: str) -> int:
    s = s.strip()
    return int(s) if s else 0


# ---------------------------------------------------------------------------


def leer_control(path) -> list[str]:
    """Archivos D o S: una ruta por línea."""
    return [linea.strip() for linea in _lineas(path) if linea.strip()]


def leer_datos(path) -> list[tuple[float, list[Isocrona]]]:
    """DATOS: por registro, (longitud, isócronas)."""
    anchos = [8] + [3, 7, 7] * 5
    registros = []
    for linea in _lineas(path):
        if not linea.strip():
            continue
        c = _campos(linea.ljust(93), anchos)
        lng = _f(c[0])
        iso = []
        for k in range(5):
            t, a, cc = _i(c[1 + 3 * k]), _f(c[2 + 3 * k]), _f(c[3 + 3 * k])
            if t == 0:
                break
            iso.append(Isocrona(t, a, cc))
        registros.append((lng, iso))
    return registros


def leer_mtr(path) -> list[list[int]]:
    """MTR: por línea [nodo, anterior1, anterior2, ...] (campos I4)."""
    filas = []
    for linea in _lineas(path):
        if not linea.strip():
            continue
        c = [_i(x) for x in _campos(linea.ljust(40), [4] * 10)]
        filas.append([c[0]] + [x for x in c[1:] if x != 0])
    return filas


def leer_lluvia(path) -> np.ndarray:
    """LLUVIAxx: primera columna (F10.2) de cada línea. Se descartan ceros al final
    (LLUVIA10 trae dos líneas 0.00 que el original no leía)."""
    vals = []
    for linea in _lineas(path):
        if not linea.strip():
            continue
        vals.append(_f(linea[:10]))
    while vals and vals[-1] == 0:
        vals.pop()
    return np.array(vals, dtype=float)


def nombre_curva(path) -> str:
    """LLUVIA02 -> "R=2"; si el nombre no tiene dos cifras de recurrencia, el nombre del archivo."""
    nombre = Path(str(path)).name
    m = re.match(r"(?i)^(?:.*_)?LLUVIA(\d{2})$", nombre)
    return f"R={int(m.group(1))}" if m else re.sub(r"^[a-z]+_", "", nombre)


@dataclass
class RotuloIzq:
    conducto: str
    cuenca: str
    tramo: str


def leer_izq(path) -> list[RotuloIzq]:
    out = []
    for linea in _lineas(path):
        if not linea.strip():
            continue
        c = _campos(linea.ljust(30), [15, 1, 5, 1, 8])
        out.append(RotuloIzq(c[0].strip(), c[2].strip(), c[4].strip()))
    return out


@dataclass
class Titulo:
    obra: str
    formula: str
    formula2: str
    pagina: int


def leer_ttl(path) -> Titulo:
    ln = _lineas(path) + ["", "", "", ""]
    return Titulo(ln[0].strip(), ln[1].strip(), ln[2].strip(), _i(ln[3][:2]) if ln[3].strip() else 0)


@dataclass
class RegistroPRT:
    q_max: float
    t_q_max: int
    longitud: float
    pendiente: float
    n: float
    presion: bool
    tipo: str
    nc: int
    dimension: float  # D (circular) o B (rect./trap.)
    h1: float
    velocidad: float
    tirante: float
    q_sumidero: float  # l/s
    phi: float
    talud: float


def leer_prt(path) -> list[RegistroPRT]:
    anchos = [7, 4, 8, 9, 7, 1, 1, 4, 7, 7, 7, 8, 9, 9, 6]
    out = []
    for linea in _lineas(path):
        if not linea.strip():
            continue
        c = _campos(linea.ljust(128), anchos)
        out.append(RegistroPRT(
            q_max=_f(c[0]), t_q_max=_i(c[1]), longitud=_f(c[2]), pendiente=_f(c[3]), n=_f(c[4]),
            presion=c[5] == "*", tipo=c[6].strip().upper(), nc=_i(c[7]), dimension=_f(c[8]),
            h1=_f(c[9]), velocidad=_f(c[10]), tirante=_f(c[11]), q_sumidero=_f(c[12]),
            phi=_f(c[13]), talud=_f(c[14]),
        ))
    return out


@dataclass
class RegistroTMP:
    nodo: int
    tr: int
    dif: float
    q_max: float
    ac: np.ndarray


def leer_tmp(path, dllv: int = 240) -> list[RegistroTMP]:
    out = []
    for linea in _lineas(path):
        if not linea.strip():
            continue
        nodo, tr, dif, q = _i(linea[0:3]), _i(linea[3:6]), _f(linea[6:12]), _f(linea[12:20])
        ac = np.array([_f(linea[20 + 8 * k : 28 + 8 * k]) for k in range(dllv)])
        out.append(RegistroTMP(nodo, tr, dif, q, ac))
    return out


# ---------------------------------------------------------------------------


def _numero(nombre: str) -> float:
    m = re.search(r"\d+", nombre)
    return float(m.group()) if m else float("inf")


def mtr_desde_izq(rotulos: list[RotuloIzq]) -> list[list[int]]:
    """Reconstruye la matriz de conexiones con la columna TRAMO ("i-j": i descarga en j)."""
    anteriores: dict[int, list[int]] = {}
    orden = []
    for k, r in enumerate(rotulos, start=1):
        m = re.match(r"\s*(\d+)\s*-\s*(\S+)", r.tramo)
        i = int(m.group(1)) if m else k
        orden.append(i)
        anteriores.setdefault(i, [])
        if m and m.group(2).isdigit():
            anteriores.setdefault(int(m.group(2)), []).append(i)
    return [[i] + anteriores.get(i, []) for i in orden]


def seccion_desde_prt(r: RegistroPRT) -> SeccionSpec:
    """Datos de diseño que reproducen un resultado del PRT (incógnita: el tirante o, en
    circulares, se verifica el caño con D y S dados)."""
    if r.tipo == "C":
        # phi = 1.005078 exacto indica que se dio el diámetro y se calculó la pendiente.
        dada_d = abs(r.phi - 1.005078) < 1e-5
        return SeccionSpec(tipo="C", nc=r.nc, n=r.n, pendiente=None if dada_d else r.pendiente,
                           diametro=r.dimension)
    if r.tipo == "R":
        return SeccionSpec(tipo="R", nc=r.nc, n=r.n, pendiente=r.pendiente, base=r.dimension, h1=r.h1 or None)
    return SeccionSpec(tipo="T", nc=r.nc, n=r.n, pendiente=r.pendiente, base=r.dimension, talud=r.talud,
                       h1=r.h1 or None)


def obra_desde_archivos(
    datos,
    mtr=None,
    lluvia=None,
    izq=None,
    ttl=None,
    prt=None,
    duracion_lluvia: int | None = None,
    mtr_de_izq: bool = False,
    lluvias_extra=(),
) -> Obra:
    """Arma una Obra a partir de los archivos originales.

    El registro k de DATOS (y de IZQ y PRT) corresponde a la fila k de MTR.
    Si ``mtr_de_izq`` es True, las conexiones se toman de la columna TRAMO de IZQ.
    Si se pasa ``prt``, los datos de diseño de cada tramo se toman de ahí.
    """
    regs = leer_datos(datos)
    rotulos = leer_izq(izq) if izq else []
    if mtr_de_izq:
        filas = mtr_desde_izq(rotulos)
    elif mtr:
        filas = leer_mtr(mtr)
    else:
        raise ValueError("Falta la matriz de conexiones (MTR o IZQ con tramos)")
    prts = leer_prt(prt) if prt else []

    titulo = leer_ttl(ttl) if ttl else None
    obra = Obra(nombre=titulo.obra if titulo else "")
    if lluvia is not None:
        valores = leer_lluvia(lluvia) if not isinstance(lluvia, np.ndarray) else lluvia
        formula = " ".join(x for x in (titulo.formula, titulo.formula2) if x) if titulo else ""
        principal = CurvaIDF.desde_tabla(valores, nombre=nombre_curva(lluvia), formula=formula)
        otras = [CurvaIDF.desde_tabla(leer_lluvia(x), nombre=nombre_curva(x)) for x in lluvias_extra]
        curvas = sorted([principal] + otras, key=lambda c: _numero(c.nombre))
        obra.fijar_curvas(curvas)
        obra.lluvia = principal
    dllv = min((c.duracion_max for c in obra.curvas_lluvia), default=240)
    obra.parametros = Parametros(duracion_lluvia=duracion_lluvia or dllv)

    for k, fila in enumerate(filas):
        if k >= len(regs):
            raise ValueError(f"MTR tiene {len(filas)} nodos y DATOS sólo {len(regs)} registros")
        lng, iso = regs[k]
        nodo = Nodo(id=fila[0], longitud=lng, isocronas=iso, anteriores=fila[1:])
        if k < len(rotulos):
            nodo.conducto, nodo.cuenca, nodo.tramo = rotulos[k].conducto, rotulos[k].cuenca, rotulos[k].tramo
        if k < len(prts):
            nodo.seccion = seccion_desde_prt(prts[k])
        obra.agregar(nodo)
    return obra


def obra_desde_control(path_d, path_s=None, **kw) -> Obra:
    """Arma la obra desde los archivos de control D (y opcionalmente S), resolviendo
    las rutas relativas a la carpeta del archivo de control (se ignora la unidad/carpeta
    original, p. ej. c:\\1\\Datos -> <carpeta>/Datos)."""
    base = Path(path_d).parent

    # DOS no distingue mayúsculas: "c:\\1\\Datos" puede ser el archivo DATOS (en Linux sí importa)
    por_nombre = {x.name.lower(): x for x in base.iterdir() if x.is_file()}

    def local(ruta: str) -> Path:
        nombre = re.split(r"[\\/]", ruta)[-1]
        return por_nombre.get(nombre.lower(), base / nombre)

    d = leer_control(path_d)
    datos, prt, lluvia, _tmp, mtr = (local(x) for x in d[:5])
    # las demás recurrencias de la misma carpeta (LLUVIA02, LLUVIA05, ...)
    extra = sorted(x for x in base.iterdir() if x.is_file() and re.match(r"(?i)^LLUVIA\w*$", x.name)
                   and x.name.lower() != lluvia.name.lower())
    kw.setdefault("lluvias_extra", extra)
    ttl = izq = None
    if path_s:
        s = leer_control(path_s)
        ttl, izq = local(s[0]), local(s[1])
    return obra_desde_archivos(datos, mtr=mtr, lluvia=lluvia, izq=izq, ttl=ttl,
                               prt=prt if prt.exists() else None, **kw)


# Nombre del archivo viejo -> rol (se reconoce por el prefijo, sin extensión)
_ROLES = [
    ("datos", r"^(DATOS|DTS)"),
    ("mtr", r"^MTR"),
    ("lluvia", r"^LLUVIA"),
    ("izq", r"^IZQ"),
    ("ttl", r"^TTL"),
    ("prt", r"^PRT"),
]


def obra_desde_subidos(archivos, mtr_de_izq: bool = False) -> Obra:
    """Arma la obra desde archivos subidos (web o API): ``archivos`` es una lista de
    ``(nombre, contenido en bytes)``. Cada archivo se reconoce por el prefijo de su nombre."""
    import tempfile

    archivos = list(archivos)
    if not archivos:
        raise ValueError("No se recibieron archivos")
    with tempfile.TemporaryDirectory() as tmp:
        rutas: dict[str, Path] = {}
        lluvias: list[Path] = []
        for nombre, contenido in archivos:
            nombre = Path(nombre or "").name
            if re.match(r"^LLUVIA", nombre.upper()):  # todas las recurrencias
                destino = Path(tmp) / f"lluvia_{nombre}"
                destino.write_bytes(contenido)
                lluvias.append(destino)
                rutas.setdefault("lluvia", destino)
                continue
            for rol, patron in _ROLES:
                if re.match(patron, nombre.upper()) and rol not in rutas:
                    rutas[rol] = Path(tmp) / f"{rol}_{nombre}"
                    rutas[rol].write_bytes(contenido)
                    break
        if lluvias:  # se calcula con la de menor recurrencia; las otras quedan para elegir
            lluvias.sort(key=lambda x: _numero(nombre_curva(x)))
            rutas["lluvia"] = lluvias[0]
        faltan = [r for r in ("datos", "lluvia") if r not in rutas]
        if faltan:
            raise ValueError("Faltan los archivos: " + ", ".join(x.upper() for x in faltan))
        mtr_de_izq = mtr_de_izq or "mtr" not in rutas
        if mtr_de_izq and "izq" not in rutas:
            raise ValueError("Falta el archivo MTR (o IZQ con la columna de tramos)")
        return obra_desde_archivos(
            rutas["datos"], mtr=rutas.get("mtr"), lluvia=rutas["lluvia"], izq=rutas.get("izq"),
            ttl=rutas.get("ttl"), prt=rutas.get("prt"), mtr_de_izq=mtr_de_izq,
            lluvias_extra=[x for x in lluvias if x != rutas["lluvia"]],
        )
