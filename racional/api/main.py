"""API REST del Método Racional (FastAPI).

Levantarla en local:  uvicorn racional.api.main:app --reload
Documentación interactiva en /docs (Swagger UI) y /redoc.
"""

from __future__ import annotations

import io
import re
from dataclasses import asdict
from typing import Literal

from fastapi import FastAPI, File, Form, HTTPException, Query, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, RedirectResponse, StreamingResponse

from .. import __version__
from ..core import clasico, hidrograma
from ..core.constantes import CONSTANTES
from ..core.hidraulica import SeccionSpec, dimensionar
from ..core.red import validar
from ..io import excel, json_io, legacy
from . import schemas as s

XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
MAX_ARCHIVO = 20 * 1024 * 1024  # bytes

DESCRIPCION = """
Dimensionamiento de desagües pluviales por el **método racional**.

Para cada nodo de la red calcula el hidrograma Q(t) minuto a minuto, toma el caudal máximo,
dimensiona el conducto con **Manning** (circular, rectangular o trapecial) y calcula el tiempo de
viaje hasta el nodo siguiente. Reproduce los resultados del programa Fortran original.

Para probar: `GET /api/v1/plantilla` devuelve una obra de ejemplo que se puede mandar tal cual a
`POST /api/v1/obras/calcular`.
"""

TAGS = [
    {"name": "obras", "description": "Validar y calcular una red completa"},
    {"name": "hidráulica", "description": "Cálculos sueltos de un conducto"},
    {"name": "archivos", "description": "Importar y exportar planillas Excel, PDF y archivos del sistema viejo"},
    {"name": "referencia", "description": "Plantilla de ejemplo y constantes del cálculo"},
]

app = FastAPI(title="Racional API", version=__version__, description=DESCRIPCION, openapi_tags=TAGS)
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["GET", "POST"], allow_headers=["*"])

ERRORES = {400: {"model": s.Error, "description": "Datos que el motor no puede calcular"}}


@app.exception_handler(ValueError)  # incluye ErrorPlanilla, ErrorHidraulico y ErrorRed
async def _error_de_datos(_: Request, e: ValueError):
    return JSONResponse(status_code=400, content={"detail": str(e)})


def _a_dominio(obra: s.Obra):
    """Pydantic -> modelo del motor, reusando la conversión de la web (completa valores por defecto)."""
    return json_io.obra_desde_dict(obra.model_dump())


def _validada(obra: s.Obra):
    o = _a_dominio(obra)
    if o.lluvia is None:
        raise ValueError("Falta la curva de lluvia")
    problemas = validar(o)
    if problemas:
        raise HTTPException(status_code=422, detail=problemas)
    return o


def _descarga(buf: io.BytesIO, tipo: str, nombre: str) -> StreamingResponse:
    buf.seek(0)
    return StreamingResponse(buf, media_type=tipo, headers={"Content-Disposition": f'attachment; filename="{nombre}"'})


def _nombre(obra, sufijo: str, ext: str) -> str:
    base = re.sub(r"[^\w\- ]", "", obra.nombre or "obra").strip() or "obra"
    return f"{base}{sufijo}.{ext}"


async def _leer(archivo: UploadFile) -> bytes:
    datos = await archivo.read(MAX_ARCHIVO + 1)
    if len(datos) > MAX_ARCHIVO:
        raise HTTPException(status_code=413, detail="El archivo supera los 20 MB")
    return datos


# --------------------------------------------------------------------------- generales


@app.get("/", include_in_schema=False)
def inicio():
    return RedirectResponse("/docs")


@app.get("/health", tags=["referencia"])
def health():
    return {"status": "ok", "version": __version__}


@app.get("/api/v1/plantilla", response_model=s.Obra, tags=["referencia"],
         summary="Obra de ejemplo (6 nodos) lista para calcular")
def plantilla():
    return json_io.obra_a_dict(excel.plantilla_ejemplo())


@app.get("/api/v1/constantes", response_model=list[s.Constante], tags=["referencia"])
def constantes():
    return [{"nombre": n, "valor": v, "unidad": u, "origen": o} for n, v, u, o in CONSTANTES]


# --------------------------------------------------------------------------- cálculo
# Los endpoints de cálculo son ``def`` (no ``async``): el cálculo usa CPU y FastAPI los corre en
# un thread aparte, así no bloquean al resto de las peticiones.


@app.post("/api/v1/obras/validar", response_model=s.Validacion, tags=["obras"],
          summary="Revisa la red sin calcular", responses=ERRORES)
def validar_obra(obra: s.Obra):
    o = _a_dominio(obra)
    problemas = validar(o)
    avisos = list(o.avisos) + [f"Nodo {n.id}: {a}" for n in o.nodos.values() for a in n.avisos]
    return {"valida": not problemas, "problemas": problemas, "avisos": avisos}


@app.post("/api/v1/obras/calcular", response_model=s.Resultados, response_model_exclude_none=True,
          tags=["obras"], summary="Caudales y conductos de toda la red", responses=ERRORES)
def calcular(
    obra: s.Obra,
    comparar_clasico: bool = Query(True, description="Agrega el método clásico (áreas fijas) para comparar"),
    hidrogramas: bool = Query(False, description="Incluye Q(t) de cada nodo e I(t), minuto a minuto"),
):
    o = _validada(obra)
    res = json_io.resultados_a_dict(o, hidrograma.calcular(o), clasico.calcular(o) if comparar_clasico else None)
    if not hidrogramas:
        res["intensidad"] = None
        for nodo in res["nodos"]:
            nodo["q"] = None
    return res


@app.post("/api/v1/hidraulica/dimensionar", response_model=s.DimensionarSalida, tags=["hidráulica"],
          summary="Dimensiona un conducto con Manning", responses=ERRORES)
def dimensionar_conducto(datos: s.DimensionarEntrada):
    """Deje vacío (`null`) el dato a despejar: el diámetro, la pendiente, la base o el tirante.
    Con todos los datos cargados verifica la capacidad del conducto."""
    sec = datos.seccion
    spec = SeccionSpec(
        tipo=sec.tipo or "C", nc=sec.nc or 1, n=sec.n or 0.013,
        pendiente=sec.pendiente / 1000 if sec.pendiente else None,
        diametro=sec.diametro, base=sec.base, tirante=sec.tirante, talud=sec.talud,
        presion=sec.presion, diametro_min=datos.diametro_min, paso_comercial=datos.paso_comercial, h1=sec.h1,
    )
    r = asdict(dimensionar(datos.q, spec))
    r["pendiente"] *= 1000
    return r


# --------------------------------------------------------------------------- archivos


@app.post("/api/v1/obras/importar", response_model=s.Obra, tags=["archivos"],
          summary="Lee una planilla Excel (formato nuevo o Libro1.xlsx)", responses=ERRORES)
async def importar(archivo: UploadFile = File(description="Planilla .xlsx")):
    return json_io.obra_a_dict(excel.leer_obra(io.BytesIO(await _leer(archivo))))


@app.post("/api/v1/obras/importar-legacy", response_model=s.Obra, tags=["archivos"],
          summary="Lee los archivos del sistema Fortran (DATOS, LLUVIAxx, MTR o IZQ, TTL, PRT)", responses=ERRORES)
async def importar_legacy(
    archivos: list[UploadFile] = File(description="Archivos del sistema viejo"),
    mtr_de_izq: bool = Form(False, description="Armar las conexiones con la columna 'tramo' del IZQ"),
):
    subidos = [(f.filename or "", await _leer(f)) for f in archivos]
    return json_io.obra_a_dict(legacy.obra_desde_subidos(subidos, mtr_de_izq=mtr_de_izq))


@app.post("/api/v1/obras/exportar", tags=["archivos"], summary="Descarga la obra o sus resultados",
          responses={200: {"content": {XLSX: {}, "application/pdf": {}}}, **ERRORES})
def exportar(
    obra: s.Obra,
    formato: Literal["obra", "resultados", "pdf"] = Query(
        "resultados", description="obra: planilla de datos; resultados: planilla de resultados; pdf: planillas para imprimir"),
):
    buf = io.BytesIO()
    if formato == "obra":
        o = _a_dominio(obra)
        excel.escribir_obra(o, buf)
        return _descarga(buf, XLSX, _nombre(o, "", "xlsx"))
    o = _validada(obra)
    if formato == "pdf":
        from ..io.pdf import escribir_pdf

        escribir_pdf(o, hidrograma.calcular(o), buf)
        return _descarga(buf, "application/pdf", _nombre(o, "_planillas", "pdf"))
    excel.escribir_resultados(o, hidrograma.calcular(o), clasico.calcular(o), buf)
    return _descarga(buf, XLSX, _nombre(o, "_resultados", "xlsx"))
