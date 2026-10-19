# Manual del sistema nuevo – Método Racional

Aplicación que dimensiona desagües pluviales (caños y canales) con el método racional. Reemplaza al
**sistema antiguo** (programas Fortran de DOS `RACIONAL.EXE`, `PLD.EXE`, `PLR.EXE`) y a la planilla
`Libro1.xlsx`. El análisis detallado y los conceptos están en [ANOTACIONES.md](ANOTACIONES.md).

## 1. Qué calcula

Para cada nodo de la red calcula el caudal con el **método variable en el tiempo** (hidrograma), el mismo
de `RACIONAL.EXE`, y dimensiona el conducto. El área que aporta A(t) y la intensidad I(t) varían minuto a
minuto: se calcula Q para cada minuto de 1 a 240 y se toma el máximo. Las cuentas se hacen como el programa
original (precisión simple y valores redondeados a 2 decimales entre nodos), así que los resultados son
**idénticos** a los del sistema antiguo (punto 5.3).

El método de áreas fijas de `Libro1.xlsx` (Q = C·Af·I(Tcf)/360) ya no se calcula.

Pasos, en orden de aguas arriba hacia aguas abajo (el orden lo arma el programa a partir de las
conexiones):

1. Arma la curva del área de la subcuenca propia, **minuto a minuto**.
2. Le suma las curvas de los nodos que recibe, **corridas por el tiempo de viaje** de cada tramo.
3. Calcula Q(t) = C·A(t)·I(t)/360 para t = 1…240 y toma **Qmáx** y **T Qmáx**.
4. Dimensiona el conducto con Manning para Qmáx y obtiene tirante y **velocidad**.
5. Calcula el **tiempo de viaje** del tramo: L / V, como el sistema antiguo.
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
| Importar sistema antiguo | Carga los archivos de texto del sistema antiguo. Necesarios: `DATOS`, `MTR`, `LLUVIA…` y `PRT` (ver punto 5.2). Se eligen o se arrastran, de a uno o todos juntos. El diálogo muestra qué archivo se reconoció y cuál falta |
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

**Aviso en rojo arriba de las pestañas.** Aparece cuando hay tramos sin conducto calculable (sin datos de
conducto, sin V fija y sin Tv fijo). En esos tramos no hay velocidad, el retardo queda en 0 y el agua llega
de golpe aguas abajo: los caudales salen **mayores** que los reales. Es lo que pasa al importar una obra del
sistema antiguo sin el archivo `PRT`.

**Pestañas**

| Pestaña | Contenido |
|---|---|
| Datos | **Arriba**, la tabla editable de nodos: la celda punteada es la incógnita; las celdas en gris muestran el valor por defecto; el botón ⋯ edita varias isócronas; "S a presión" solo existe en rectangulares con la pendiente vacía (en circulares la presión es un resultado). **Abajo**, a la izquierda el diagrama de la **red** (el agua corre hacia la derecha, color del nodo = Qmáx, grosor de la flecha = caudal del tramo, informa nodos inexistentes o en ciclo) y a la derecha la **ficha del nodo seleccionado** con sus resultados principales y su hidrograma. Clic en una fila o en un nodo del diagrama lo selecciona en los dos: la fila se resalta, el nodo lleva un aro y se atenúa lo que no drena a él. "Ver en Resultados" y "Abrir en Hidrograma" llevan a esas pestañas con el nodo filtrado |
| Lluvia y parámetros | Fórmula de lluvia, gráfico I(d), tiempo de viaje, tiempo de entrada, diámetro mínimo y el recuadro de constantes del cálculo (solo lectura) |
| Resultados | Tabla con las columnas de la hoja MUR (ver abajo). Clic en una fila → hidrograma de ese nodo |
| Hidrograma | Curvas Q(t) de los nodos del filtro, superpuestas. Hasta 8 nodos van en color con leyenda y su Qmáx marcado; con más, en gris, y al pasar el mouse se resalta una. Con un solo nodo se ve el detalle con su Qmáx. Tooltip con t, Q(t) e I(t) |
| Ayuda | Guía rápida para el ingeniero |

**Filtro de nodos** (en Resultados e Hidrograma, se aplica a los dos): Todos, **Nodo** (los nodos
finales: los que no descargan en otro), Ninguno, rangos escritos ("1-10, 15, 22"), todo lo que está
**aguas arriba de** un nodo (el colector completo) o una lista con casillas. El botón rápido activo se ve en
azul; al escribir rangos o elegir "aguas arriba de" no queda ninguno marcado. Clic en una curva deja solo ese nodo.

**Columnas de Resultados.** Los encabezados usan el nombre completo con la sigla entre paréntesis y la unidad
entre corchetes, por ejemplo "Tc propio (Tci) [min]": Tc propio (Tci), Área propia (Ai), Área acumulada (Af), C,
Caudal máximo (Qmáx), Tiempo del máximo (TQmáx), L, S, n, sección, V, tirante, retardo (TR), sumidero y avisos.
Ai, Af y Tci son los nombres de las hojas `A` y `Tc` de Libro1.

Todos los valores de la pestaña **Lluvia y parámetros** son **valores por defecto** en una obra nueva y en el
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
.venv\Scripts\python -m racional importar "Método Racional/Método Racional/RACIONAL" --mtr-de-izq -o haras.xlsx
```

| Comando | Qué hace |
|---|---|
| `plantilla <archivo>` | Genera una planilla de ejemplo |
| `calcular <obra.xlsx> [-o salida] [--pdf]` | Calcula y genera `<obra>_resultados.xlsx` (y el PDF con `--pdf`) |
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

**Fórmula en pantalla (una por obra).** En **Lluvia y parámetros** siempre se puede calcular con una fórmula
I = a · d^b − c, aunque la obra traiga solo tablas:
- en **Recurrencia (R)** se elige "Fórmula (a, b, c)…": se crea con los valores de Capital Federal de la recurrencia
  que estaba elegida;
- o se escriben a, b, c (y la recurrencia de la fórmula) directamente: al cambiar uno se pasa a calcular con la
  fórmula;
- o se aprieta **Usar** en una fila de la tabla "Régimen de lluvias en Capital Federal" (valores de referencia para
  R = 2, 5, 10, 25, 50 y 100 años).

Los campos a, b, c muestran siempre la **curva en uso**: con la fórmula seleccionada, sus valores; con una tabla
seleccionada quedan vacíos y en gris se ven los a, b, c que reproducen esa tabla (si escribís en uno, se pasa a la
fórmula partiendo de esos valores). La fila de Capital Federal que coincide con la curva en uso queda resaltada
("En uso"); si la lluvia de la obra no es de Capital Federal (por ejemplo `LLUVIA10` de MB: 649,41; −0,619; 0) no se
resalta ninguna.

Las tablas de la obra no se borran: quedan en el selector como "R=10 (tabla)" y se puede volver a ellas. La fórmula se
llama "Fórmula R=…" y, al guardar el Excel, va a las filas a, b, c de la hoja `Obra` junto con la recurrencia
seleccionada.

No hay curvas "de fábrica": una obra nueva vacía arranca solo con la fórmula de R = 2. El ejemplo trae las cinco
curvas de la hoja LLUVIA de Libro1 (R = 2, 5, 10, 25 y 50). La recurrencia usada figura en el mensaje al calcular,
en la descripción de Resultados, en el título de la hoja Resultados y en el PDF.

### 3.4 Tiempo de viaje en los caños

El tiempo de viaje de cada tramo se decide en este orden (gana el primero que esté cargado):

| Prioridad | Dato | Tiempo de viaje |
|---|---|---|
| 1 | **Tv fijo (min)** del nodo | Ese valor, tal cual |
| 2 | **V fija (m/s)** del nodo | Largo / V fija, redondeado a minutos, con el arrastre del redondeo. Equivale a la columna Vesc de `Libro1.xlsx` |
| 3 | Ninguno de los dos (lo normal; como el sistema antiguo) | Largo / velocidad del conducto dimensionado, redondeado a minutos. Lo que se pierde al redondear se arrastra al nodo siguiente |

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
- **Faltan datos o no hay solución hidráulica:** el nodo no se dimensiona y se toma retardo 0. Además
  aparece el aviso general en rojo (punto 2.2), porque con retardo 0 los caudales aguas abajo salen mayores.

### 3.7 Valores por defecto (siempre con aviso)

Todos los datos del proyecto vienen del Excel o de la pantalla. Si una celda queda vacía, se usa un
valor por defecto y **se avisa**, para que nunca se calcule con un dato que nadie cargó sin saberlo:

| Celda vacía | Valor usado | Dónde se ve el aviso |
|---|---|---|
| Parámetros de la hoja `Obra` (duración, tiempo de entrada, diámetro mínimo, paso comercial) | Los de la tabla de la hoja `Obra` (punto 4) | Fila "Avisos de la obra" en `Resultados`, consola y mensaje en pantalla |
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
| Nombre del conducto, Nombre de la cuenca, Tramo | Opcional | Rótulos para las planillas (como el `IZQ` del sistema antiguo); no intervienen en el cálculo. Si el Tramo queda vacío, las planillas lo arman con la red: "3-10" si el 3 descarga en el 10 (la salida queda vacía). También se aceptan los encabezados "Conducto" y "Cuenca" |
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

`d (min) | R=2 | R=5 | …`, con duraciones 1, 2, 3… sin saltos. Si existe, reemplaza a la fórmula. Debajo del
encabezado puede ir una fila `Ecuación` con el texto de la ecuación de cada columna (para las planillas). En la hoja
`Obra`, la fila "Ecuación de la lluvia (texto para las planillas)" es el texto de la curva seleccionada.

### Planilla de resultados

| Hoja | Contenido | |
|---|---|---|
| `Resultados` | Las **mismas columnas que la planilla impresa**: Nodo, Tramo, Tc (min), A (ha, área propia), C, Qmáx (m³/s), TQmáx (min), Long. (m), Pend. (‰, 1 decimal), n (3 decimales), Sección, Tirante (m), Veloc. (m/s), Sumidero (l/s). Arriba, el nombre de la obra, la ecuación de la lluvia y los avisos de la obra | Variable en el tiempo |
| `Hidrogramas` | Q(t) de cada nodo para t = 1…240 e I(t) | Variable en el tiempo |

El PDF (`--pdf`, o menú Archivo → Planillas para imprimir) trae la planilla de datos y la de resultados, como imprimían `PLD.EXE` y
`PLR.EXE`. La de resultados tiene las mismas columnas que la hoja `Resultados`.

**Sección:** `CIRC 1 x D=0.50m`, `RECT 1 x B=0.80m H=0.60m` o `TRAP 1 x B=0.50m H=0.50m t=1:1` (cantidad de
conductos, diámetro o ancho, altura H1 si está cargada y talud 1:m en trapeciales); "(a presión)" cuando corresponde
y "—" si el tramo no tiene conducto.

**Tc:** en los nodos sin área propia (empalmes) se informa 6, como la planilla del sistema antiguo.

**Encabezado:** la ecuación de la lluvia usada, por ejemplo `I = 649.41 x d-0.619 (R = 10 años)`. **Se arma sola:**
- curva de fórmula: con sus coeficientes a, b, c;
- curva de tabla (hoja `Lluvia` o archivo `LLUVIAxx`): con la fórmula I = a·d^b − c que reproduce la tabla. Las tablas
  del sistema antiguo se generaron con una fórmula, así que se recupera exacta (`LLUVIA02` → 343; −0,481; 12). Si la
  tabla no responde a esa forma, dice "Lluvia de la tabla de intensidades".

La recurrencia "(R = … años)" se agrega del nombre de la curva. Si se quiere otro texto, se puede escribir en
**Lluvia y parámetros → Ecuación en las planillas** (opcional). Es solo texto: el cálculo usa siempre la curva.

Las planillas de obras anteriores que tenían "Tiempo de viaje: constante" se abren igual, con un aviso: el tiempo de
viaje se calcula siempre con L / V (o con V fija / Tv fijo por tramo).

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
| Cuentas en precisión simple (REAL*4) y valores a 2 decimales en `TMP` | Se emulan igual: los resultados coinciden al centésimo |

### 5.2 Importar obras del sistema antiguo

Desde la web ("Importar sistema antiguo") o con `python -m racional importar`. En el diálogo los archivos se
agregan con **Elegir archivos** o **arrastrándolos** al recuadro, de a uno o todos juntos y en una o varias veces
(se puede agregar la carpeta entera: lo que no se usa se marca "no se usa" y se ignora). Agregar de nuevo un archivo
con el mismo nombre lo reemplaza; cada uno se puede quitar con ✕. Si la importación da error (por ejemplo, falta un
archivo), lo agregado queda para sumar el que falta y volver a importar.

| Archivo | ¿Necesario? | Qué se toma |
|---|---|---|
| `DATOS` (o `DTS…`) | **Sí** | Longitud de cada tramo e isócronas (T, A, C) de cada subcuenca |
| `MTR` | **Sí**, salvo que se use el `IZQ` | Conexiones entre nodos |
| `LLUVIA…` | **Sí** | Intensidades. Conviene subir todas las recurrencias (`LLUVIA02`, `LLUVIA10`, …): se elige una en pantalla |
| `PRT` | **Sí**, para obtener el mismo resultado | Conductos (tipo, N°, n, pendiente, D o B, talud). `RACIONAL.EXE` los pedía **por teclado** durante la corrida y solo quedaron guardados en el `PRT`. Sin él no hay velocidad, el retardo es 0 y los caudales salen mayores. Con él, además, se verifica el resultado (punto 5.3) |
| `D` | No | Archivo de control: indica con qué `LLUVIA` se hizo la corrida, y esa queda seleccionada |
| `IZQ` | No | Rótulos (conducto, cuenca, tramo); con "tramo" también las conexiones (opción `--mtr-de-izq`) |
| `TTL` | No | Nombre de la obra y texto de la fórmula |
| `TMP`, `S`, `*.EXE` | No se usan | `TMP` es un archivo intermedio del cálculo |

Al importar con el `PRT`, el mensaje informa la **verificación**: "los N nodos dan el mismo Qmáx y TQmáx" o la
lista de nodos que difieren.

Los archivos del sistema antiguo terminan con el carácter de fin de archivo de DOS y usan
codificación CP437; el importador los lee directamente.

### 5.3 Verificación contra el sistema antiguo

Las pruebas (`.venv\Scripts\python -m pytest`) recalculan las corridas guardadas del sistema antiguo y
comparan con sus archivos `PRT` y `TMP`:

| Obra | Nodos | Resultado |
|---|---|---|
| Haras | 99 (canales trapeciales) | Coinciden los 240 valores de A(t) de cada nodo, Qmáx, T Qmáx, retardo, velocidad, tirante y sumidero |
| Esmeraldas | 41 (caños circulares) | Ídem |
| MB (`b10`, lluvia R = 10) | 100 (canales trapeciales) | Ídem. Nodo 100: 8,63 m³/s a los 34 min, igual que `MB-PLANILLA-MUR-10años.pdf` |
| `Libro1.xlsx` | 6 | Se reproduce la hoja `MUR` |

Para coincidir al centésimo, el cálculo emula dos detalles del Fortran original: las variables son de
precisión simple (un 0,095 queda 0,0949999 y se graba 0,09) y el archivo `TMP` graba 0,00 los valores menores
que 0,01.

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
| TV min | Cálculo (L / V / 60) | **Retardo (min)** en `Resultados` |
| Tf min | Cálculo (Tc acumulado) | No se usa: el método variable en el tiempo busca el máximo de Q(t) |
| Af ha | Cálculo (área acumulada) | **A acum. (ha)** |
| R (años) | Dato | **Recurrencia** en la hoja `Obra` (elige la columna de la hoja `Lluvia`) |
| I (mm/h) | Cálculo: I(Tf) | No se usa: la intensidad varía con el tiempo, I(t) (hoja `Hidrogramas`) |
| Q (m³/s) | Cálculo (áreas fijas) | El resultado es **Qmáx** (método variable en el tiempo) |

La app agrega **T inicio** (cuándo empieza a aportar la subcuenca), que Libro1 no tenía.

**Las demás hojas de Libro1**

| Hoja | Qué contenía | En la app |
|---|---|---|
| N | Nodo y los nodos que recibe | Hoja **`Conexiones`** o columna **"Recibe de"** |
| A | Cálculo intermedio del área acumulada | No se carga: se muestra como **A acum.** |
| Tc | Tci (dato) y Tcf (cálculo) | Tci = columna **Tc**; Tcf no se usa |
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
| `Resultados` | Pestaña Resultados (la pantalla muestra además retardo, área acumulada y avisos) | Tc, A propia, C, Qmáx, TQmáx, Long., pendiente, n, sección, tirante, V, sumidero | Un valor por nodo: el pico de Q(t) |
| `Hidrogramas` | Pestaña **Hidrograma** | Q(t) de cada nodo e I(t), para t = 1…240 min | **Varía con el tiempo**: el gráfico marca el pico (Qmáx) |
| PDF | Menú **Archivo → Planillas para imprimir** | Planillas de datos y de resultados | — |
