# Tormenta de Diseño

Reemplaza la planilla `TCpara Fran.xlsx`: tiempo de concentración de la cuenca, ecuación de la lluvia
y tormenta de diseño por el método de **bloques alternados**, para una o varias recurrencias a la vez.

Es independiente de Racional (raíz del repositorio): tiene su propio entorno y su propio `.exe`.
**Todos los comandos de abajo se corren desde esta carpeta** (`cd TormentaDiseno`).

| Forma | Cómo |
|---|---|
| **Programa de Windows** | `dist\TormentaDiseno.exe`: doble clic, no requiere instalar nada |
| **Página web** | `.venv\Scripts\python -m flask --app tormenta.web.app run --port 5001` y abrir http://localhost:5001 |

## Uso

1. **Tiempo de concentración**: área (ha), longitud del cauce (m), cota superior y de descarga (m).
   Calcula Tc por California, Témez, Snyder y Kirpich y el promedio. Se adopta la **duración de la
   tormenta** (h), mayor o igual al promedio; si se deja vacía, se usa el promedio redondeado hacia arriba.
2. **Lluvia**: `I = A / (d + B)^C` (I en mm/h, d en min). Trae los parámetros de la planilla
   (R = 2, 5, 10, 20, 25, 50 y 100 años); se pueden cambiar, agregar o quitar.
3. **Tormenta de diseño**: se marcan las recurrencias y el intervalo Δt (min). Para cada d = Δt, 2Δt, …
   hasta la duración: intensidad, precipitación acumulada (I·d/60), parcial (diferencia con el paso
   anterior) y la **distribución en bloques alternados**: el mayor en el centro (posición ⌈n/2⌉), el 2.º a su
   derecha, el 3.º a su izquierda, y así hasta los extremos. Si Δt no divide la duración, el último bloque
   es más corto y se avisa.

Se recalcula solo al cambiar un dato; los datos quedan guardados para la próxima vez.
**Descargar Excel** genera las hojas `TC`, `LLUVIA` y `Tormenta Diseno` con el formato de la planilla
original y un gráfico de barras por recurrencia.

## Verificación

```bash
.venv\Scripts\python -m pytest
```

`tests/test_regresion.py` reproduce todos los valores de `TCpara Fran.xlsx` (Tc de los cuatro métodos,
promedio, y las columnas Dur., Inten., Acum., Parcial y Dist. Bloques Alter. para R = 5, 10 y 50 años).

## Estructura

```
tormenta/core/   tc.py (4 métodos), lluvia.py, tormenta.py (bloques alternados), modelo.py (JSON)
tormenta/io/     excel.py
tormenta/web/    app.py (Flask) + templates/ + static/ (sin dependencias externas)
tormenta/desktop.py (TormentaDiseno.exe), tormenta.spec (PyInstaller)
```

## Generar el .exe

```bash
py -3.12 -m venv .venv
.venv\Scripts\pip install -r requirements.txt
.venv\Scripts\pyinstaller tormenta.spec --noconfirm
```
