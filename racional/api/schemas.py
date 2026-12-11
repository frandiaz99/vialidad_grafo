"""Modelos Pydantic de la API: validan la entrada y documentan la salida en OpenAPI.

El formato es el mismo JSON que usa la interfaz web (``racional.io.json_io``), así que una obra
exportada desde la web se puede mandar tal cual a la API y viceversa.
"""

from __future__ import annotations

from typing import Annotated, Literal

from pydantic import BaseModel, BeforeValidator, ConfigDict, Field, model_validator


def _numero(v):
    """Acepta lo que manda una planilla o un formulario: "" es vacío y "1,5" es 1.5."""
    if isinstance(v, str):
        v = v.strip().replace(",", ".")
        return v or None
    return v


def _tipo(v):
    if isinstance(v, str):
        return v.strip().upper() or None
    return v


Num = Annotated[float | None, BeforeValidator(_numero)]
Entero = Annotated[int | None, BeforeValidator(_numero)]


class Parametros(BaseModel):
    """Parámetros de la obra. Si falta alguno se usa el valor por defecto y se informa en ``avisos``."""

    duracion_lluvia: Entero = Field(None, gt=0, le=1440, description="Duración máxima de lluvia (min). Por defecto 240")
    modo_tv: Literal["L/V", "constante"] | None = Field(
        None, description="Tiempo de viaje: longitud / velocidad del conducto, o un valor constante")
    tv_constante: Entero = Field(None, ge=0, description="Tiempo de viaje constante (min), si modo_tv es 'constante'")
    t_inicio: Entero = Field(None, ge=0, description="Tiempo de entrada por defecto (min). Por defecto 5")
    diametro_min: Num = Field(None, ge=0, description="Diámetro mínimo para caños circulares (m)")
    paso_comercial: Num = Field(None, gt=0, description="Paso de diámetros comerciales (m). Por defecto 0,10")


class CurvaLluvia(BaseModel):
    """Curva intensidad-duración: por fórmula ``I = a·d^b − c`` o por tabla (un valor por minuto)."""

    nombre: str = Field("", examples=["R=2"])
    formula: str = ""
    coeficientes: list[Num] | None = Field(
        None, min_length=2, max_length=3, description="[a, b, c] de I = a·d^b − c (mm/h), p. ej. [343, -0.481, 12]")
    valores: list[float] = Field(default_factory=list, description="I (mm/h) para d = 1, 2, … minutos")

    @model_validator(mode="after")
    def _formula_o_tabla(self):
        tiene_formula = bool(self.coeficientes) and all(x is not None for x in self.coeficientes[:2])
        if not tiene_formula and not self.valores:
            raise ValueError("Cada curva necesita los coeficientes [a, b, c] o la tabla de valores")
        return self


class Lluvia(BaseModel):
    seleccion: str | None = Field(None, description="Curva con la que se calcula (nombre o recurrencia). Por defecto, la primera")
    curvas: list[CurvaLluvia] = Field(min_length=1)


class Seccion(BaseModel):
    """Conducto del tramo que sale del nodo. El dato vacío (``null``) es la incógnita a despejar."""

    tipo: Annotated[Literal["C", "R", "T"] | None, BeforeValidator(_tipo)] = Field(
        None, description="C circular, R rectangular, T trapecial. Por defecto C")
    nc: Entero = Field(None, ge=1, description="Cantidad de conductos en paralelo. Por defecto 1")
    n: Num = Field(None, gt=0, description="Rugosidad de Manning. Por defecto 0,013")
    pendiente: Num = Field(None, gt=0, description="Pendiente (‰)")
    diametro: Num = Field(None, gt=0, description="Diámetro (m), circulares")
    base: Num = Field(None, gt=0, description="Ancho de fondo (m), rectangulares y trapeciales")
    tirante: Num = Field(None, gt=0, description="Tirante (m), rectangulares y trapeciales")
    talud: Num = Field(None, ge=0, description="Talud m (horizontal : vertical), trapeciales")
    presion: bool = Field(False, description="Rectangular con pendiente incógnita: calcular a sección llena")
    h1: Num = Field(None, ge=0, description="Altura total del conducto (m), solo se informa")


class Nodo(BaseModel):
    id: int
    conducto: str = ""
    cuenca: str = ""
    tramo: str = Field("", examples=["1-3"])
    longitud: Num = Field(0.0, ge=0, description="Largo del tramo que sale del nodo (m)")
    anteriores: list[int] = Field(default_factory=list, description="Nodos que descargan en este")
    isocronas: list[tuple[int, Num, Num]] = Field(
        default_factory=list,
        description="Subcuenca propia como [t (min), área (ha), C]; el área se interpola entre puntos",
        examples=[[[5, 0.0, 0.6], [15, 1.0, 0.6]]],
    )
    seccion: Seccion = Field(default_factory=Seccion)
    v_fija: Num = Field(None, gt=0, description="Velocidad fija (m/s): tiempo de viaje = L / v_fija")
    tv_fijo: Num = Field(None, ge=0, description="Tiempo de viaje fijo del tramo (min), tiene prioridad")


class Obra(BaseModel):
    """Una red de desagües: nodos, conexiones, subcuencas, lluvia y parámetros."""

    nombre: str = ""
    parametros: Parametros = Field(default_factory=Parametros)
    lluvia: Lluvia
    nodos: list[Nodo] = Field(min_length=1)
    avisos_carga: list[str] = Field(default_factory=list, description="Valores por defecto usados al leer el archivo")

    @model_validator(mode="after")
    def _ids_unicos(self):
        vistos, repetidos = set(), set()
        for n in self.nodos:
            (repetidos if n.id in vistos else vistos).add(n.id)
        if repetidos:
            raise ValueError(f"Hay nodos repetidos: {sorted(repetidos)}")
        return self


# --------------------------------------------------------------------------- salida


class Hidraulica(BaseModel):
    model_config = ConfigDict(extra="ignore")

    tipo: str
    nc: int
    n: float
    dimension: float = Field(description="Diámetro (C) o ancho de fondo (R, T), m")
    tirante: float = Field(description="m")
    velocidad: float = Field(description="m/s")
    pendiente: float = Field(description="‰")
    talud: float
    presion: bool = Field(description="True si el conducto existente no alcanza y trabaja a presión")
    incognita: str = Field(description="Qué se despejó: diámetro, pendiente, tirante, base o verificación")
    phi: float = Field(description="Ángulo seco del caño circular (rad)")
    h1: float | None = None


class Clasico(BaseModel):
    q: float = Field(description="Caudal por el método clásico (m³/s)")
    tc: int = Field(description="Tiempo de concentración (min)")
    intensidad: float = Field(description="mm/h")
    area: float = Field(description="Área acumulada (ha)")
    c_eq: float = Field(description="C equivalente")
    tv: int
    origen_tv: str
    hidraulica: Hidraulica | None
    avisos: list[str]


class ResultadoNodo(BaseModel):
    id: int
    q_max: float = Field(description="Caudal máximo del hidrograma (m³/s)")
    t_q_max: int = Field(description="Minuto en que ocurre el caudal máximo")
    tr: int = Field(description="Tiempo de viaje del tramo (min)")
    origen_tv: str
    tc_propio: int
    c_propio: float
    area_propia: float = Field(description="ha")
    area: float = Field(description="Área acumulada (ha)")
    longitud: float
    q_sumidero: float = Field(description="Caudal del sumidero de la subcuenca propia (l/s)")
    hidraulica: Hidraulica | None
    avisos: list[str]
    q: list[float] | None = Field(None, description="Hidrograma Q(t) en m³/s, minuto a minuto (con hidrogramas=true)")
    clasico: Clasico | None = Field(None, description="Método clásico, para comparar (con comparar_clasico=true)")


class Resultados(BaseModel):
    nodos: list[ResultadoNodo] = Field(description="En orden de cálculo, de aguas arriba hacia aguas abajo")
    avisos_obra: list[str]
    lluvia: str = Field(description="Curva de lluvia usada")
    intensidad: list[float] | None = Field(None, description="I(t) en mm/h (con hidrogramas=true)")


class Validacion(BaseModel):
    valida: bool
    problemas: list[str] = Field(description="Errores de la red: nodos inexistentes, ciclos, descargas dobles")
    avisos: list[str] = Field(description="Valores por defecto que se usarían al calcular")


class DimensionarEntrada(BaseModel):
    q: float = Field(gt=0, description="Caudal a conducir (m³/s)", examples=[0.8])
    seccion: Seccion = Field(examples=[{"tipo": "C", "n": 0.013, "pendiente": 2}])
    diametro_min: float = Field(0.0, ge=0, description="Diámetro mínimo (m)")
    paso_comercial: float = Field(0.1, gt=0, description="Paso de diámetros comerciales (m)")


class DimensionarSalida(BaseModel):
    tipo: str
    nc: int
    n: float
    q_total: float = Field(description="m³/s")
    q_conducto: float = Field(description="m³/s por conducto")
    pendiente: float = Field(description="‰")
    velocidad: float = Field(description="m/s")
    tirante: float = Field(description="m")
    area: float = Field(description="Área mojada por conducto (m²)")
    diametro: float
    base: float
    talud: float
    capacidad: float = Field(description="Caudal que puede llevar cada conducto (m³/s)")
    presion: bool
    incognita: str


class Constante(BaseModel):
    nombre: str
    valor: float
    unidad: str
    origen: str


class Error(BaseModel):
    detail: str | list[str]
