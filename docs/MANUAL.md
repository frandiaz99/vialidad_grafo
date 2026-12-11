# Manual del sistema nuevo – Método Racional

Aplicación que dimensiona desagües pluviales (caños y canales) con el método racional. Reemplaza al
**sistema antiguo** (programas Fortran de DOS `RACIONAL.EXE`, `PLD.EXE`, `PLR.EXE`) y a la planilla
`Libro1.xlsx`. El análisis detallado y los conceptos están en [ANOTACIONES.md](ANOTACIONES.md).

## 1. Qué calcula

Para cada nodo de la red calcula el caudal con **dos métodos** y dimensiona el conducto:

| Método | ¿Qué varía con el tiempo? | Uso en el sistema nuevo |
|---|---|---|
| **Variable en el tiempo** (hidrograma) | El área que aporta A(t) y la intensidad I(t). Se calcula Q para cada minuto de 1 a 240 y se toma el máximo | **Resultado principal.** Es el cálculo del sistema antiguo; da los mismos resultados |
| **De áreas fijas** (clásico) | Solo I, evaluada una vez en I(Tc). El área es fija: la suma de todas las áreas | **Solo para comparar.** Es el cálculo de `Libro1.xlsx` (con sus errores corregidos) |

Pasos, en orden de aguas arriba hacia aguas abajo (el orden lo arma el programa a partir de las
conexiones):

1. Arma la curva del área de la subcuenca propia, **minuto a minuto**.
2. Le suma las curvas de los nodos que recibe, **corridas por el tiempo de viaje** de cada tramo.
3. Calcula Q(t) = C·A(t)·I(t)/360 para t = 1…240 y toma **Qmáx** y **T Qmáx**.
4. Dimensiona el conducto con Manning para Qmáx y obtiene tirante y **velocidad**.
5. Calcula el **tiempo de viaje** del tramo: L / V (o un valor constante).
6. Calcula el **caudal del sumidero** de la subcuenca propia.

## 2. Formas de uso

Las tres usan el mismo motor de cálculo.

### 2.1 Programa de Windows (`Racional.exe`)

Doble clic en `dist\Racional.exe`. No requiere instalar nada y funciona sin internet. Abre una ventana
con la misma interfaz que la página web. Requiere Windows 10/11; si falta el componente WebView2, se
abre en el navegador.

### 2.2 Página web

```bash
.venv\Scripts\python -m flask --app racional.web.app run
```

Luego abrir http://localhost:5000. Para publicarla en un servidor interno se puede usar `waitress`.

**Pantalla de inicio.** Al abrir la app se elige con qué obra trabajar:

| Opción | Qué hace |
|---|---|
| Abrir Excel | Carga una planilla de obra (ver punto 4) |
| Importar sistema antiguo | Carga los archivos del sistema antiguo (`DATOS`, `MTR`, `LLUVIA…`, `IZQ`, `TTL`, `PRT`) |
| Obra nueva vacía | Empieza sin nodos, con los parámetros por defecto. Con **Archivo → Guardar Excel de la obra** se obtiene una planilla vacía con el formato correcto |
| Continuar | Aparece si hay una obra de la sesión anterior en este equipo |

El ejemplo de `Libro1.xlsx` ya no está en la pantalla de inicio; sigue disponible con
`python -m racional plantilla ejemplo.xlsx` (línea de comandos).

**Barra superior**

| Elemento | Qué hace |
|---|---|
| Obra | Nombre de la obra (editable) |
| Calcular | Fuerza el cálculo. **No hace falta usarlo**: la obra se recalcula sola un instante después de cada cambio |
| Estado (junto a Calcular) | "Actualizado · lluvia R=…", "Cambios sin calcular…", "Calculando…" o el error de datos que impide calcular |
| Archivo ▾ | Guardar Excel de la obra · Descargar resultados (.xlsx) · Planillas para imprimir (PDF). Los dos últimos se habilitan cuando los resultados están al día |
| Inicio | Vuelve a la pantalla de inicio (avisa si hay cambios sin guardar en Excel) |

**Pestañas**

| Pestaña | Contenido |
|---|---|
| Datos | **Arriba**, la tabla editable de nodos: la celda punteada es la incógnita; las celdas en gris muestran el valor por defecto; el botón ⋯ edita varias isócronas; "S a presión" solo existe en rectangulares con la pendiente vacía (en circulares la presión es un resultado). **Abajo**, a la izquierda el diagrama de la **red** (el agua corre hacia la derecha, color del nodo = Qmáx, grosor de la flecha = caudal del tramo, informa nodos inexistentes o en ciclo) y a la derecha la **ficha del nodo seleccionado** con sus resultados principales y su hidrograma. Clic en una fila o en un nodo del diagrama lo selecciona en los dos: la fila se resalta, el nodo lleva un aro y se atenúa lo que no drena a él. "Ver en Resultados" y "Abrir en Hidrograma" llevan a esas pestañas con el nodo filtrado |
| Lluvia y parámetros | Fórmula de lluvia, gráfico I(d), tiempo de viaje, tiempo de entrada, diámetro mínimo y el recuadro de constantes del cálculo (solo lectura) |
| Resultados | Selector **Completo** (variable en el tiempo) / **Simplificado** (áreas fijas) / **Comparación**; cada vista muestra solo sus columnas. Clic en una fila → hidrograma de ese nodo |
| Hidrograma | Curvas Q(t) de los nodos del filtro, superpuestas. Hasta 8 nodos van en color con leyenda y su Qmáx marcado; con más, en gris, y al pasar el mouse se resalta una. Con un solo nodo se ve el detalle: Qmáx del completo y Q del simplificado en su Tc. Tooltip con t, Q(t) e I(t) |
| Ayuda | Guía rápida para el ingeniero |

**Filtro de nodos** (en Resultados e Hidrograma, se aplica a los dos): Todos, **Nodo** (los nodos
finales: los que no descargan en otro), Ninguno, rangos escritos ("1-10, 15, 22"), todo lo que está
**aguas arriba de** un nodo (el colector completo) o una lista con casillas. El botón rápido activo se ve en
azul; al escribir rangos o elegir "aguas arriba de" no queda ninguno marcado. Clic en una curva deja solo ese nodo.

**Vistas de Resultados.** Los encabezados usan el nombre completo con la sigla entre paréntesis y la unidad
entre corchetes, por ejemplo "Tc propio (Tci) [min]":

| Vista | Columnas principales |
|---|---|
| Completo | Tc propio (Tci), Área propia (Ai), Área acumulada (Af), C, Caudal máximo (Qmáx), Tiempo del máximo (TQmáx), L, S, n, sección, V, tirante, retardo (TR), sumidero. No tiene Tc acumulado (Tcf): el método completo no lo usa, busca el máximo de Q(t) |
| Simplificado | Ai, Af, Coef. equivalente (Ceq), Tci, Tc acumulado (Tcf), Intensidad (I) = I(Tcf), Caudal (Q), sección, Tv |
| Comparación | Para cada nodo: bloque **Método completo (diseño)** con Qmáx, TQmáx y sección; bloque **Método simplificado (referencia)** con Q, Tcf y sección; y **Diferencia**: cuánto más da el completo (%) y si cambia la sección. Las filas donde cambia la sección se resaltan |

Ai, Af, Tci y Tcf son los nombres de las hojas `A` y `Tc` de Libro1: Ai = área propia, Af = área acumulada,
Tci = Tc propio, Tcf = Tc acumulado.

En la pestaña **Lluvia y parámetros**, "Tiempo de viaje constante (Tv)" solo se puede editar si el modo es
"Tv constante". Todos los valores de esa pestaña son **valores por defecto** en una obra nueva y en el
ejemplo; al abrir un Excel se reemplazan por los de sus hojas `Obra` y `Lluvia`.

La obra en edición se guarda en el navegador y se puede retomar con "Continuar".

### 2.3 Línea de comandos

```bash
.venv\Scripts\python -m racional plantilla obra.xlsx
```

```bash
.venv\Scripts\python -m racional calcular obra.xlsx --pdf
```

```bash
.venv\Scripts\python -m racional importar tests/datos/ejemplo_legacy --mtr-de-izq -o ejemplo.xlsx
```

| Comando | Qué hace |
|---|---|
| `plantilla <archivo>` | Genera una planilla de ejemplo |
| `calcular <obra.xlsx> [-o salida] [--pdf] [--sin-clasico]` | Calcula y genera `<obra>_resultados.xlsx` (y el PDF con `--pdf`) |
| `importar <carpeta o archivo D> [-s S] [--mtr-de-izq] -o <obra.xlsx>` | Convierte una obra del sistema antiguo a la planilla nueva |

## 3. Casos que considera

### 3.1 Red

- Cualquier cantidad de nodos y de nodos anteriores por nodo (el sistema antiguo admitía 450 y 3).
- Numeración libre: no hace falta que sea contigua ni ordenada.
- Controla que no haya nodos inexistentes, ciclos, un nodo que se reciba a sí mismo, ni un nodo que
  descargue en dos lugares. Si pasa, avisa y no calcula.

### 3.2 Subcuenca propia (área variable en el tiempo)

| Caso | Cómo se carga | Cómo varía el área |
|---|---|---|
| Simple (el habitual) | T inicio, Tc, A, C en la hoja `Nodos` | 0 hasta T inicio, recta hasta A en Tc, después fija |
| Sin T inicio | Solo Tc, A, C | Se usa el tiempo de entrada por defecto (5 min) |
| Varias isócronas | Hoja `Isocronas` (o botón ⋯): puntos T, A, C | Recta entre cada par de puntos, después fija |
| Nodo sin área propia (empalme) | A = 0 o vacío | No aporta; solo transmite lo de aguas arriba |

### 3.3 Lluvia

| Caso | Cómo se carga |
|---|---|
| Fórmula I = a·d^b − c | Hoja `Obra` (por defecto 343; −0,481; 12, Capital Federal, 2 años), con su nombre en "Fórmula lluvia: nombre / recurrencia" |
| Tabla por minuto | Hoja `Lluvia`, con una columna por recurrencia (R=2, R=5, …) |
| Varias recurrencias | La obra guarda **todas** las curvas (cada columna de la hoja `Lluvia`, la fórmula y, al importar del sistema antiguo, todos los archivos `LLUVIA02/05/10/50` de la carpeta). Se calcula con **una**: la de "Recurrencia seleccionada (R)" de la hoja `Obra`, o la elegida en el selector **Recurrencia (R)** de la pantalla. Si no se indica, se usa la primera (con aviso) |

No hay curvas "de fábrica": una obra nueva vacía arranca solo con la fórmula de R = 2. El ejemplo trae las cinco
curvas de la hoja LLUVIA de Libro1 (R = 2, 5, 10, 25 y 50). La recurrencia usada figura en el mensaje al calcular,
en la descripción de Resultados, en el título de la hoja Resultados y en el PDF.

### 3.4 Tiempo de viaje en los caños

El tiempo de viaje de cada tramo se decide en este orden (gana el primero que esté cargado):

| Prioridad | Dato | Tiempo de viaje |
|---|---|---|
| 1 | **Tv fijo (min)** del nodo | Ese valor, tal cual |
| 2 | **V fija (m/s)** del nodo | Largo / V fija, redondeado a minutos, con el arrastre del redondeo. Equivale a la columna Vesc de `Libro1.xlsx` |
| 3 | Modo de la obra `constante` | El mismo valor para todos los tramos (por ejemplo, 3 min) |
| 4 | Modo de la obra `L/V` (como el sistema antiguo) | Largo / velocidad del conducto dimensionado, redondeado a minutos. Lo que se pierde al redondear se arrastra al nodo siguiente |

La columna "Origen del retardo" de los resultados indica cuál se usó. En pantalla, el retardo impuesto
se marca con `*`.

### 3.5 Conductos

En cada nodo se cargan los datos conocidos y **se deja vacía la incógnita**.

| Tipo | Datos que se cargan | Qué calcula |
|---|---|---|
| **C** circular | Pendiente | Diámetro, redondeado hacia arriba al comercial (paso 0,10 m) y respetando el diámetro mínimo; el tirante se ajusta al caudal |
| **C** circular | Diámetro | Pendiente necesaria, con llenado de caudal máximo (0,938·D) |
| **C** circular | Diámetro y pendiente | Verifica: si entra, calcula tirante y V; si no entra, lo marca **a presión** y calcula la pendiente de funcionamiento a presión |
| **R** rectangular | Dos de base, pendiente y tirante | La tercera. Si falta la pendiente y se marca "a presión", la calcula a sección llena |
| **T** trapecial | Tres de base, pendiente, tirante y talud | La cuarta |

Además, en todos los tipos:
- **N° de conductos:** reparte el caudal entre conductos iguales en paralelo.
- **n de Manning:** por defecto 0,013 (hormigón).
- **H1:** altura total del canal; solo se informa en las planillas.

### 3.6 Avisos

El cálculo no se detiene por un nodo con problemas: ese nodo queda con un aviso en la columna "Avisos".
- **Faltan datos o no hay solución hidráulica:** el nodo no se dimensiona y se toma retardo 0.
- **Tc mayor que la duración de lluvia disponible:** se avisa en el método de áreas fijas.

### 3.7 Valores por defecto (siempre con aviso)

Todos los datos del proyecto vienen del Excel o de la pantalla. Si una celda queda vacía, se usa un
valor por defecto y **se avisa**, para que nunca se calcule con un dato que nadie cargó sin saberlo:

| Celda vacía | Valor usado | Dónde se ve el aviso |
|---|---|---|
| Parámetros de la hoja `Obra` (tiempo de viaje, Tv constante, duración, tiempo de entrada, diámetro mínimo, paso comercial) | Los de la tabla de la hoja `Obra` (punto 4) | Fila "Avisos de la obra" en `Resultados`, consola y mensaje en pantalla |
| Sin hoja `Lluvia` ni fórmula | 343; −0,481; 12 | Igual que la anterior |
| n de Manning | 0,013 | Columna "Avisos" del nodo |
| N° de conductos | 1 | Columna "Avisos" del nodo |
| Tipo | C (circular) | Columna "Avisos" del nodo |
| C, con área cargada | 0: **la subcuenca no aporta caudal** | Columna "Avisos" del nodo |
| T inicio de un nodo | El tiempo de entrada de la obra | Sin aviso: es el uso previsto de ese parámetro |

En la pantalla, las celdas vacías muestran en gris el valor que se va a usar. Las obras importadas del
sistema antiguo traen todos los valores, así que no generan avisos.

### 3.8 Constantes del cálculo (no editables)

Estas constantes no son datos del proyecto: salen de las unidades y de la geometría. Son las mismas
que tenía el código Fortran del sistema antiguo. Se muestran como información en la hoja `Obra` (en
gris) y en la pestaña "Lluvia y parámetros", pero **no se leen**: modificarlas en el Excel no cambia el
cálculo.

| Constante | Valor | Origen |
|---|---|---|
| Conversión a m³/s | 360 | Q = C·A·I / 360 con A en ha e I en mm/h |
| Conversión a l/s (sumidero) | 0,36 | La misma conversión, en litros por segundo |
| Ángulo de llenado de caudal máximo | 1,00507815 rad | Un caño circular conduce el máximo con tirante 0,938·D |
| Coeficiente de caudal a llenado máximo | 0,33528 | Manning con ese llenado |
| Coeficiente de velocidad a llenado máximo | 0,43811 | Manning con ese llenado |
| Coeficiente de caño a presión | 10,294 | Manning a caño lleno (4^(10/3)/π²) |
| Paso de tiempo | 1 min | Q(t) se calcula minuto a minuto |

Están definidas en `racional/core/constantes.py`.

## 4. Planilla Excel nueva

Se puede generar con `python -m racional plantilla obra.xlsx`. Los nombres de hojas y columnas no
distinguen mayúsculas ni acentos.

**Planillas con el formato de Libro1.** "Abrir Excel" también acepta planillas armadas como
`Libro1.xlsx` (hojas `Datos`, `N`, `LLUVIA` y, opcionalmente, `MUR`). Se reconocen solas y se convierten así:

| Hoja de Libro1 | Se toma como | Detalle |
|---|---|---|
| `Datos` | Nodos | Nodo, Tramo, T (Tc), A, C, Long. y Vesc (como V fija). R (años) elige la recurrencia. TV, Tf, Af, I y Q no se leen porque son cálculos |
| `N` | Conexiones | Nodo y los nodos que recibe |
| `LLUVIA` | Curvas de lluvia | Una por columna (R=2, R=5, …); se toleran las filas de título y de unidades |
| `MUR` | Conductos | Tipo, N°, B o D, H1, talud, pendiente (x1000) y n. Si no está, los conductos quedan sin datos y se avisa |

Los parámetros de obra que Libro1 no tiene (tiempo de entrada, duración, etc.) toman los valores por defecto,
con aviso. Después de abrirla, **Archivo → Guardar Excel de la obra** la guarda con el formato nuevo.

En cualquier planilla, la hoja `Lluvia` puede tener filas de título o de unidades antes de los datos: los datos
empiezan en la primera fila con una duración numérica y el encabezado es la fila de arriba que empieza con "d".

### Hoja `Obra` (parámetro | valor)

| Parámetro | Por defecto |
|---|---|
| Nombre de la obra | — |
| Tiempo de viaje (L/V o constante) | L/V |
| Tv constante (min) | 3 |
| Duración máxima de lluvia (min) | 240 |
| Tiempo de entrada por defecto (min) | 5 |
| Diámetro mínimo (m) | 0 |
| Paso de diámetros comerciales (m) | 0,10 |
| Recurrencia seleccionada (R) | la primera curva (con aviso si hay varias) |
| Fórmula lluvia: nombre / recurrencia | "Fórmula" |
| Fórmula lluvia a, b, c | 343; −0,481; 12 (se usa si se cargan, o si no hay hoja `Lluvia`) |

Debajo de los parámetros hay un bloque gris **"Constantes del cálculo"** que es solo informativo (punto 3.8).

### Hoja `Nodos` (una fila por nodo)

| Columna | Fija / calculada | Descripción |
|---|---|---|
| Nodo | Fija | Número del nodo |
| Conducto, Cuenca, Tramo | Fija | Rótulos (como el `IZQ` del sistema antiguo) |
| Long. (m) | Fija | Largo del tramo que sale del nodo |
| T inicio (min) | Fija | Cuándo empieza a aportar la subcuenca (vacío = tiempo de entrada por defecto) |
| Tc (min) | Fija | Cuándo aporta completa |
| A (ha) | Fija | Área propia |
| C | Fija | Coeficiente de escorrentía |
| Tipo (C/R/T) | Fija | Circular, rectangular o trapecial |
| N° conductos | Fija | Por defecto 1 |
| n Manning | Fija | Por defecto 0,013 |
| Pendiente (‰), D (m), B (m), Tirante (m), Talud m | **Vacía = se calcula** | Ver punto 3.5 |
| H1 (m) | Fija | Solo informativa |
| A presión (S/N) | Fija | Solo rectangulares con pendiente incógnita |
| V fija (m/s) | Opcional | Velocidad impuesta del tramo (la columna Vesc de Libro1 se reconoce con ese nombre). Ver punto 3.4 |
| Tv fijo (min) | Opcional | Tiempo de viaje impuesto del tramo; tiene prioridad sobre V fija |

### Hoja `Conexiones`

`Nodo | Recibe | Recibe | …`: los nodos que descargan en cada nodo. Se aceptan varios en una misma
celda ("1, 2").

### Hoja `Isocronas` (opcional)

`Nodo | T (min) | A (ha) | C`, varias filas por nodo. Reemplaza T inicio / Tc / A / C de la hoja
`Nodos` para ese nodo.

### Hoja `Lluvia` (opcional)

`d (min) | R=2 | R=5 | …`, con duraciones 1, 2, 3… sin saltos. Si existe, reemplaza a la fórmula.

### Planilla de resultados

| Hoja | Contenido | Método |
|---|---|---|
| `Resultados` | **Formato de la hoja MUR** (planilla PLR del sistema antiguo): Nodo, Tramo, T (Tc propio), A (acumulada), C, Qmáx, TQmáx, Long., Pend. (x1000), n Manning, Secciones (Tipo, N°, B o D, H1, talud), V, H (tirante). A la derecha, columnas adicionales: conducto, cuenca, recibe de, sumidero (l/s), retardo y su origen, presión, avisos. Arriba, la lluvia y los avisos de la obra | Variable en el tiempo |
| `Clásico` | Área propia (Ai), Área acumulada (Af), Ceq, Tc propio (Tci), Tc acumulado (Tcf), Intensidad (I), Caudal (Q), sección, Tv y su origen | Áreas fijas |
| `Comparación` | Mismo formato que la vista Comparación: bloques método completo / simplificado / diferencia, con una explicación arriba | Ambos |
| `Hidrogramas` | Q(t) de cada nodo para t = 1…240 e I(t) | Variable en el tiempo |

El PDF (`--pdf`, o menú Archivo → Planillas para imprimir) trae la planilla de datos y la de resultados, como imprimían `PLD.EXE` y
`PLR.EXE`.

## 5. Sistema antiguo

### 5.1 Correspondencia con el sistema nuevo

| Sistema antiguo | Sistema nuevo |
|---|---|
| `RACIONAL.EXE`, interactivo nodo por nodo | Cálculo de toda la red de una vez. Para cambiar un conducto se edita la fila y se recalcula; aguas abajo se actualiza solo |
| Preguntas en pantalla (tipo, n, dimensiones con 0 en la incógnita) | Columnas de la hoja `Nodos` (celda vacía = incógnita) |
| "¿Desea emplear un diámetro mínimo?" | Parámetro en la hoja `Obra` |
| `DATOS` (L e isócronas) | Hoja `Nodos` (o `Isocronas`) |
| `MTR` (máximo 3 anteriores) | Hoja `Conexiones` (sin límite) |
| `LLUVIA02/05/10/50` | Fórmula o hoja `Lluvia` con varias recurrencias |
| `IZQ`, `TTL` | Columnas Conducto/Cuenca/Tramo y nombre de la obra |
| `TMP` (archivo interno) | Hoja `Hidrogramas` |
| `PRT` + `PLR.EXE` por LPT1 | Hoja `Resultados` y PDF |
| `PLD.EXE` por LPT1 | PDF (planilla de datos) |
| Solo método variable en el tiempo | Variable en el tiempo + áreas fijas para comparar |

### 5.2 Importar obras del sistema antiguo

Desde la web ("Importar sistema viejo", seleccionando los archivos juntos) o con
`python -m racional importar`.

| Archivo | Obligatorio | Qué se toma |
|---|---|---|
| `DATOS` (o `DTS…`) | Sí | Longitudes e isócronas |
| `LLUVIA…` | Sí | Intensidades |
| `MTR` | Sí, salvo que se use el `IZQ` | Conexiones |
| `IZQ` | No | Rótulos; con "tramo" también las conexiones (opción `--mtr-de-izq`) |
| `TTL` | No | Nombre de la obra y texto de la fórmula |
| `PRT` | No | Conductos ya diseñados (tipo, N°, n, pendiente, D o B, talud) |

Los archivos del sistema antiguo terminan con el carácter de fin de archivo de DOS y usan
codificación CP437; el importador los lee directamente.

### 5.3 Verificación contra el sistema antiguo

Las pruebas (`.venv\Scripts\python -m pytest`) recalculan una obra en el formato del
sistema antiguo y la planilla `Libro1.xlsx`. Los datos de obras reales se quitaron del repositorio:

| Obra | Nodos | Resultado |
|---|---|---|
| Obra real A (no publicada) | 99 (canales trapeciales) | Coincidieron Qmáx, T Qmáx, retardo, velocidad, tirante y sumidero. Un empate numérico en un nodo, por la precisión simple del Fortran |
| Obra real B (no publicada) | 41 (caños circulares) | Coincidieron todos los valores |
| Obra inventada (`tests/datos/ejemplo_legacy`) | 12 (caños, canal rectangular y trapeciales) | Prueba de regresión: sus `PRT` y `TMP` los generó el motor ya verificado |
| `Libro1.xlsx` | 6 | Se reproducen la hoja `MUR` (variable en el tiempo) y la hoja `Datos` (áreas fijas) |

## 6. Instalación para desarrollo y generación del .exe

```bash
py -3.12 -m venv .venv
```

```bash
.venv\Scripts\pip install -r requirements.txt
```

```bash
.venv\Scripts\pyinstaller racional.spec --noconfirm
```

El `.exe` queda en `dist\Racional.exe`.

## 7. Dónde está cada dato

### 7.1 De `Libro1.xlsx` a la app

**Hoja `Datos` de Libro1**

| Columna de Libro1 | ¿Dato o cálculo? | En la app |
|---|---|---|
| Nodo | Dato | Columna **Nodo** (pestaña Datos / hoja `Nodos`) |
| Tramo | Dato (rótulo) | Columna **Tramo** |
| T min | Dato: Tc de la subcuenca propia | Columna **Tc (min)** |
| A ha | Dato: área propia | Columna **A (ha)** |
| C | Dato | Columna **C** |
| Long. m | Dato | Columna **Long. (m)** |
| Vesc. m/s | Dato | Columna **V fija (m/s)** (opcional). Si queda vacía, la velocidad sale del caño dimensionado |
| TV min | Cálculo (L / V / 60) | **Retardo (min)** en `Resultados` y **Tv** en `Clásico` |
| Tf min | Cálculo (Tc acumulado) | **Tc** de la hoja `Clásico` y del bloque "Método de áreas fijas" |
| Af ha | Cálculo (área acumulada) | **A acum. (ha)** |
| R (años) | Dato | **Recurrencia** en la hoja `Obra` (elige la columna de la hoja `Lluvia`) |
| I (mm/h) | Cálculo: I(Tc) | **I (mm/h)** en la hoja `Clásico` |
| Q (m³/s) | Cálculo | **Q** del método de áreas fijas. El resultado principal es **Qmáx** (método variable en el tiempo) |

La app agrega **T inicio** (cuándo empieza a aportar la subcuenca), que Libro1 no tenía.

**Las demás hojas de Libro1**

| Hoja | Qué contenía | En la app |
|---|---|---|
| N | Nodo y los nodos que recibe | Hoja **`Conexiones`** o columna **"Recibe de"** |
| A | Cálculo intermedio del área acumulada | No se carga: se muestra como **A acum.** |
| Tc | Tci (dato) y Tcf (cálculo) | Tci = columna **Tc**; Tcf = **Tc** del método de áreas fijas |
| LLUVIA | Tabla d \| R=2 \| R=5 … | Hoja **`Lluvia`** (mismo formato) o fórmula a, b, c de la hoja `Obra` |
| MUR | Resultados con el formato del sistema antiguo | Hoja **`Resultados`**, pestaña Resultados y PDF. Tipo, N°, n y Pend. pasan a ser **datos** de la hoja `Nodos`; D/B, tirante y V se calculan |

**¿Por qué la app recalcula lo que en Libro1 ya estaba calculado?** Af, Tf, TV, I y Q son fórmulas
que dependen de los datos. Recalcularlas mantiene todo coherente cuando cambia un dato, y evita
arrastrar los errores de las fórmulas de Libro1 (el 3er nodo anterior mal tomado y el Tv del tramo
equivocado; ver `ANOTACIONES.md`).

### 7.2 Planilla de entrada ↔ pantallas

| Hoja | Pantalla | Contenido |
|---|---|---|
| `Obra` | Pestaña **Lluvia y parámetros** y el nombre arriba | Parámetros de la obra y constantes informativas |
| `Nodos` | Pestaña **Datos**, una fila por nodo | Rótulos, Long., subcuenca (T inicio, Tc, A, C), conducto y tiempo de viaje opcional (V fija, Tv fijo) |
| `Conexiones` | Columna **"Recibe de"** | Nodos que descargan en cada nodo |
| `Isocronas` | Botón **⋯** de cada fila | Varios puntos T:A:C por nodo |
| `Lluvia` | Texto "Se usa una tabla de N valores" | Intensidad por minuto y recurrencia |

Cargar el Excel con **Abrir Excel** o editar en pantalla es equivalente. **Archivo → Guardar Excel de la obra** escribe
estas mismas hojas.

Qué es fijo y qué varía con el tiempo en la entrada:
- **Fijos:** Nodo, Recibe de, Long., T inicio, Tc, A, C, Tipo, N°, n, H1, V fija, Tv fijo.
- **Incógnita:** la celda vacía entre Pend., D, B, Tirante y Talud; la calcula la app.
- **Varía con el tiempo:** con T inicio, Tc y A la app arma la curva A(t), minuto a minuto.

### 7.3 Planilla de resultados ↔ pantallas

| Hoja | Pantalla | Qué muestra | ¿Fijo o en el tiempo? |
|---|---|---|---|
| `Resultados` | Pestaña Resultados, vista **Completo** (mismas columnas, formato MUR) | T, A acum., C, Qmáx, TQmáx, Long., pendiente, n, sección, V, tirante, retardo y su origen, sumidero, avisos | Un valor por nodo: el pico de Q(t) |
| `Clásico` | Pestaña Resultados, bloque "Método de áreas fijas" | A acum., C equivalente, Tc, I(Tc), Q, sección, Tv | Todo fijo |
| `Comparación` | Columna **Dif. %** | Q de los dos métodos y su diferencia | — |
| `Hidrogramas` | Pestaña **Hidrograma** | Q(t) de cada nodo e I(t), para t = 1…240 min | **Varía con el tiempo**: el gráfico marca el pico (Qmáx) y el punto del método de áreas fijas |
| PDF | Menú **Archivo → Planillas para imprimir** | Planillas de datos y de resultados | — |
