# Racional API: storm drain sizing with the rational method

[![CI](https://github.com/frandiaz99/vialidad_grafo/actions/workflows/ci.yml/badge.svg)](https://github.com/frandiaz99/vialidad_grafo/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.11%20%7C%203.12-blue)
![FastAPI](https://img.shields.io/badge/FastAPI-Pydantic%20v2-009688)

A REST API that sizes urban storm drain networks. Given a network of nodes, their catchments and a
rainfall curve, it computes the design flow at every node and sizes each pipe or channel.

It is a Python rewrite of a Fortran program for DOS (`RACIONAL.EXE`, 1983-1994), and it
**reproduces the original program's results** on two real networks of 99 and 41 nodes (that data
is not published; the repo ships an invented example instead).

**Live demo:** _add the Render URL here_ · **Interactive docs:** `/docs` (Swagger UI) and `/redoc`

## What it does

For each node, from upstream to downstream (the order comes from a topological sort of the graph):

1. Builds the runoff area curve C·A(t) of its own catchment, minute by minute (isochrones).
2. Adds the curves of the upstream nodes, shifted by each pipe's travel time.
3. Computes the hydrograph Q(t) = C·A(t)·I(t) / 360 and takes the peak flow.
4. Sizes the conduit for that peak with **Manning's equation**: circular, rectangular or trapezoidal,
   solving for whichever value is left empty (diameter, slope, depth or width) and rounding pipes up
   to commercial diameters.
5. Gets the flow velocity and from it the travel time to the next node.

It also runs the classic fixed-area rational method side by side, for comparison.

## Quick start

```bash
pip install -r requirements-api.txt
uvicorn racional.api.main:app --reload
# open http://localhost:8000/docs
```

Or with Docker:

```bash
docker build -t racional-api .
docker run -p 8000:8000 racional-api
```

## Endpoints

| Method | Path | What it does |
|---|---|---|
| `GET` | `/health` | Health check |
| `GET` | `/api/v1/plantilla` | Example network (6 nodes), ready to send to `/calcular` |
| `POST` | `/api/v1/obras/validar` | Checks the network graph: missing nodes, cycles, nodes draining into two nodes |
| `POST` | `/api/v1/obras/calcular` | Peak flow, timing and conduit size for every node. `?hidrogramas=true` adds Q(t) |
| `POST` | `/api/v1/hidraulica/dimensionar` | Sizes a single conduit with Manning's equation |
| `POST` | `/api/v1/obras/importar` | Reads an Excel workbook (`.xlsx`) |
| `POST` | `/api/v1/obras/importar-legacy` | Reads the original Fortran input files |
| `POST` | `/api/v1/obras/exportar` | Downloads the inputs or the results as Excel, or the print sheets as PDF |
| `GET` | `/api/v1/constantes` | Constants used by the calculation and where they come from |

Errors: `422` for invalid input (Pydantic validation, or a network with cycles) and `400` when the
data is valid but cannot be calculated, always with a readable `detail`.

### Example: size one pipe

```bash
curl -X POST http://localhost:8000/api/v1/hidraulica/dimensionar \
  -H "Content-Type: application/json" \
  -d '{"q": 0.8, "seccion": {"tipo": "C", "n": 0.013, "pendiente": 2}}'
```

A flow of 0.8 m³/s on a 2‰ slope needs a 0.90 m pipe:

```json
{"tipo": "C", "diametro": 0.9, "velocidad": 1.45, "tirante": 0.73, "capacidad": 0.8, "incognita": "diámetro"}
```

### Example: calculate a whole network

```bash
curl -s http://localhost:8000/api/v1/plantilla \
  | curl -s -X POST http://localhost:8000/api/v1/obras/calcular \
      -H "Content-Type: application/json" -d @-
```

The outlet node of the example (6.25 ha drained) peaks at 0.64 m³/s after 20 minutes of rain and
gets a 0.90 m pipe.

## Design

```
racional/core/   calculation engine, pure Python + NumPy, no web code
                 (rainfall curves, Manning hydraulics, hydrographs, network graph)
racional/io/     Excel, JSON, PDF and legacy Fortran file formats
racional/api/    FastAPI app (main.py) and Pydantic models (schemas.py)
racional/web/    the original Flask web page (same engine)
racional/cli.py  command line; racional/desktop.py  Windows app (PyInstaller)
```

- The engine knows nothing about HTTP, so the API, the web page, the CLI and the Windows `.exe` all
  share it.
- Pydantic models validate types and ranges (positive Manning's n, known conduit types, unique node
  ids) and generate the OpenAPI schema. They also accept spreadsheet-style input such as `"2,5"` or
  empty cells.
- Calculation endpoints are plain `def`: the work is CPU-bound, so FastAPI runs them in a thread pool
  instead of blocking the event loop.
- The API is stateless: the whole network travels in the request.

## Tests

```bash
pip install -r requirements-dev.txt
ruff check .
pytest --cov=racional
```

- **Validated against the original Fortran:** on two real networks (99 nodes with trapezoidal
  channels, 41 with circular pipes) the engine matched the original output files in peak flow, peak
  time, travel time, velocity, depth and inlet flow. Those files belong to real projects and are not
  in the repo.
- **Regression tests** on an invented 12-node network in the legacy file format
  (`tests/datos/ejemplo_legacy`, built by `tests/datos/generar_ejemplo_legacy.py`).
- **API tests** with FastAPI's `TestClient`: happy paths, validation errors, file import and export.
- GitHub Actions runs lint and tests on Python 3.11 and 3.12, then builds the Docker image and
  calls the running container.

## Deploy (free)

The repo includes `render.yaml`. In Render: **New > Blueprint**, pick this repo, and it builds the
`Dockerfile`. On the free plan the service sleeps after 15 minutes without traffic and takes about a
minute to wake up.

## More

- [docs/LEEME.md](docs/LEEME.md): overview in Spanish, Excel workbook format, legacy migration.
- [docs/MANUAL.md](docs/MANUAL.md): user manual (Spanish).
- [docs/ANOTACIONES.md](docs/ANOTACIONES.md): analysis of the original Fortran system (Spanish).
