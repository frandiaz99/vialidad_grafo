# Método Racional – desagües pluviales

Reescritura en Python del sistema Fortran de DOS `RACIONAL.EXE` / `PLD.EXE` / `PLR.EXE`
(carpeta `Método Racional/`). Calcula los caudales de una red de desagües por el método
racional **por hidrogramas** (el mismo algoritmo del original) y, para comparar, por el método
**clásico** de la planilla `Libro1.xlsx`. Después dimensiona cada conducto con Manning.

Este repositorio también incluye **[TormentaDiseno/](TormentaDiseno/README.md)**: tiempo de concentración de la
cuenca y tormenta de diseño por bloques alternados (reemplaza la planilla `TCpara Fran.xlsx`). Es un programa
aparte, con su propio `.exe`, y todos sus comandos se corren desde esa carpeta.

Documentación:
- [docs/MANUAL.md](docs/MANUAL.md): cómo se usa, casos que considera, planilla Excel y relación con el sistema antiguo.
- [docs/ANOTACIONES.md](docs/ANOTACIONES.md): análisis del sistema antiguo, los dos métodos (variable en el tiempo y de áreas fijas), variables y problemas encontrados.

Tres formas de usarlo, todas con el mismo motor de cálculo:

| Forma | Cómo |
|---|---|
| **Programa de Windows** | `dist\Racional.exe`: doble clic, no requiere instalar nada |
| **Página web** | `.venv\Scripts\python -m flask --app racional.web.app run` y abrir http://localhost:5000 |
| **Línea de comandos** | `.venv\Scripts\python -m racional calcular obra.xlsx --pdf` |

## Planilla de entrada (Excel)

Para generar una planilla de ejemplo: `python -m racional plantilla obra.xlsx`.

| Hoja | Contenido |
|---|---|
| `Obra` | Nombre, tiempo de viaje (`L/V` o `constante`), Tv constante, duración máxima de lluvia, tiempo de entrada por defecto, diámetro mínimo, paso de diámetros comerciales y fórmula de lluvia `I = a·d^b − c` |
| `Nodos` | Una fila por nodo: rótulos, longitud del tramo, subcuenca (T inicio, Tc, A, C) y conducto (tipo C/R/T, N°, n, pendiente en ‰, D, B, tirante, talud, H1, a presión). **La celda vacía es la incógnita.** |
| `Conexiones` | `Nodo \| Recibe \| Recibe \| …`, con cualquier cantidad de nodos anteriores |
| `Isocronas` | *(opcional)* `Nodo \| T \| A \| C`, varias filas por nodo, para subcuencas que no crecen linealmente |
| `Lluvia` | *(opcional)* `d (min) \| R=2 \| R=5 \| …`. Si existe, reemplaza a la fórmula; la columna se elige con "Recurrencia" en la hoja `Obra` |

Los resultados salen en un `.xlsx` con las hojas `Resultados` (formato de la planilla de PLR),
`Clásico`, `Comparación` e `Hidrogramas` (Q(t) de cada nodo). Con `--pdf` también se generan las
dos planillas para imprimir.

## Migrar obras del sistema viejo

```bash
python -m racional importar "Método Racional/Método Racional/RACIONAL" --mtr-de-izq -o haras.xlsx
```

Lee los archivos de control `D` y `S` y, a partir de ellos, `DATOS`, `MTR`, `LLUVIAxx`, `IZQ`,
`TTL` y `PRT`. Del `PRT` toma los conductos ya diseñados. Con `--mtr-de-izq`, las conexiones se
arman con la columna "tramo" del `IZQ` (`3-8` significa que el nodo 3 descarga en el 8). Es
necesario en Haras, porque su `MTR` es de otra versión de la red. En la web, el mismo proceso
está en el botón **Importar sistema viejo**.

## Verificación

```bash
.venv\Scripts\python -m pytest
```

- **Haras** (99 nodos, canales trapeciales) y **Esmeraldas** (41 nodos, caños circulares):
  reproducen los `PRT`/`TMP` del programa original en Qmáx, T(Qmáx), retardo, velocidad,
  tirante y caudal de sumidero. Solo hay un empate numérico en Haras nodo 99 (2,6355 contra
  2,6353), causado por la precisión simple del Fortran.
- **Libro1.xlsx**: se reproducen la hoja `MUR` (hidrogramas) y la hoja `Datos` (método clásico).

## Estructura

```
racional/core/   lluvia.py, hidraulica.py (Manning), hidrograma.py (RCNL11/12), clasico.py, red.py, modelo.py
racional/io/     legacy.py (archivos viejos), excel.py, json_io.py, pdf.py
racional/web/    app.py (Flask) + templates/ + static/ (sin dependencias externas)
racional/cli.py, racional/desktop.py (Racional.exe), racional.spec (PyInstaller)
```

## Generar el .exe

```bash
py -3.12 -m venv .venv
.venv\Scripts\pip install -r requirements.txt
.venv\Scripts\pyinstaller racional.spec --noconfirm
```
