# Anotaciones: análisis del sistema antiguo y del método racional

Notas del análisis de los archivos de `Método Racional/` y de `Libro1.xlsx`, escritas para
alguien de sistemas (no de hidráulica).

**Nombres que se usan en este documento**

| Nombre | Qué es |
|---|---|
| **Sistema antiguo** | Los programas Fortran de DOS `RACIONAL.EXE`, `PLD.EXE` y `PLR.EXE` (1983–1994) y sus archivos de texto |
| **Sistema nuevo** | La aplicación en Python de la carpeta `racional/` (`.exe`, web y línea de comandos). Ver [MANUAL.md](MANUAL.md) |
| **Método variable en el tiempo** (hidrograma) | El cálculo del sistema antiguo, que el sistema nuevo reproduce. El área que aporta **varía con el tiempo**: A(t) |
| **Método de áreas fijas** (clásico) | El cálculo de `Libro1.xlsx`. El área es **fija**: la suma de todas las áreas, con una sola intensidad I(Tc) |

---

## 1. Glosario

| Término | Significado | Unidad |
|---|---|---|
| Q (caudal) | Volumen de agua por segundo | m³/s (l/s en sumideros) |
| A (área) | Superficie de la cuenca que drena a un punto | ha |
| C (coef. de escorrentía) | Fracción de la lluvia que escurre (0 a 1) | — |
| I (intensidad) | Cuánto llueve | mm/h |
| d o t (duración) | Cuánto dura la lluvia | min |
| Tc (tiempo de concentración) | Tiempo en que toda la subcuenca aporta (llega la gota más lejana) | min |
| T inicio (tiempo de entrada) | Cuándo empieza a llegar agua de la subcuenca | min |
| Tv o TR (tiempo de viaje / retardo) | Lo que tarda el agua en recorrer un caño: L / V | min |
| L | Largo del caño o tramo | m |
| V | Velocidad del agua en el conducto | m/s |
| Nodo | Punto de la red (una boca de tormenta, un empalme) con su subcuenca propia | — |
| Isócrona | Punto (T, A, C) del diagrama área-tiempo de una subcuenca | — |
| Manning | Fórmula de capacidad de un caño o canal | — |
| n de Manning | Rugosidad del material (0,013 hormigón; 0,020 canal de tierra/pasto) | — |
| S (pendiente) | Inclinación del caño | m/m (se carga en ‰) |
| Tirante (H) | Altura del agua dentro del conducto | m |
| Talud (m) | Inclinación de las paredes de un canal trapecial (horizontal : vertical) | — |
| Sumidero | Boca de tormenta que capta el agua de la subcuenca propia | l/s |
| /360 | Conversión de ha·mm/h a m³/s | — |

**Fórmula racional:** Q = C · A · I / 360

**Fórmula de Manning:** V = (1/n) · R^(2/3) · S^(1/2) y Q = V · Área mojada, donde R = área mojada / perímetro mojado.
Es la "capacidad" del conducto, algo así como el ancho de banda de un enlace: dimensionar es elegir
el caño comercial más chico cuya capacidad sea mayor o igual al caudal.

---

## 2. Sistema antiguo

### 2.1 Programas

Todos son ejecutables de DOS de 16 bits compilados con Microsoft FORTRAN (1987). Por eso no corren
en Windows de 64 bits y hoy dependen de Windows XP o anterior.

| Ejecutable | Código fuente | Qué hace |
|---|---|---|
| `RACIONAL.EXE` | `RCNL11.FOR` + hidráulica | Motor de cálculo interactivo: caudales, dimensionamiento, retardos. Graba `TMP` y `PRT` |
| `RACION-2.EXE` | `RCNL12.FOR` | Igual, más una opción de "ecuación de lluvia 2" que está rota (lee una columna que los archivos de lluvia no tienen, daría I = 0) |
| `PLD.EXE` | `PLDAT.FOR` | Imprime por LPT1 la planilla de **datos** |
| `PLR.EXE` | `PLRES.FOR` | Imprime por LPT1 la planilla de **resultados** |
| `IZQ.EXE` | `IZQ.FOR` | Carga a mano los rótulos: conducto, cuenca, tramo |
| `DAT/RAC/RES.BAT` | — | Lanzadores de PLD, RACIONAL y PLR |

El `RACIONAL.EXE` en uso sale de `RCNL11.FOR`. Se comprobó buscando dentro de cada ejecutable los
mensajes que escribe cada versión del código.

Código fuente (`Racional subrutinas/SUBRUT/`, Fortran 77, texto plano; abrir con codificación CP437):

| Archivo | Contenido |
|---|---|
| `RCNL11.FOR`, `RCNL12.FOR` | Programa principal |
| `CRCLR.FOR` | Caño circular |
| `RCTNGLR.FOR` | Conducto rectangular |
| `TRPCL.FOR` | Canal trapecial |
| `PHI_V_H.FOR` | Llenado, velocidad y tirante de un caño circular parcialmente lleno |
| `F_RCNL6.FOR` | Ecuaciones de Manning escritas como f(x) = 0 |
| `DCTMC.FOR`, `INTRVL.FOR` | Resolución de ecuaciones por bisección |
| `PLDAT`, `PLRES` (y `…ESM`) | Planillas impresas (las `ESM` con encabezado "CONSULBAIRES") |
| `PD.FOR`, `PR.FOR` | Versiones de 1992 de las planillas, que imprimen a archivo |

### 2.2 Archivos de datos (texto de ancho fijo, sin extensión)

| Archivo | Formato Fortran | Contenido |
|---|---|---|
| `D` | 5 líneas | Rutas de DATOS, PRT, LLUVIA, TMP y MTR (para RACIONAL.EXE) |
| `S` | 4 líneas | Rutas de TTL, IZQ, PRT y DATOS (para PLD y PLR) |
| `TTL` | texto | Nombre de la obra y la fórmula de lluvia |
| `DATOS` | `F8.2, 5×(I3, F7.2, F7.2)` | Por nodo: L y hasta 5 isócronas (T, A, C) |
| `MTR` | `10I4` | Nodo y hasta 3 nodos anteriores |
| `LLUVIA02/05/10/50` | `F10.2` | I (mm/h) para d = 1…240 min, recurrencia de 2, 5, 10 y 50 años |
| `IZQ` | `15A1,1X,5A1,1X,8A1` | Rótulos: conducto, cuenca, tramo ("3-8" = el nodo 3 descarga en el 8) |
| `TMP` | `2I3, F6.2, F8.2, 240F8.2` | Interno: nodo, retardo, resto del redondeo, Qmáx, C·A(t) acumulado |
| `PRT` | varios | Resultados: Qmáx, T Qmáx, L, S, n, tipo, N°, D o B, V, tirante, sumidero, φ, talud |

Ejemplo de una línea de `DATOS`: `150.00  5 0.00 0.40  16 1.62 0.40` significa caño de 150 m; el área
de la subcuenca vale 0 ha a los 5 min y crece en línea recta hasta 1,62 ha a los 16 min, con C = 0,40.

`LLUVIA02` es exactamente I = 343 · d^(-0,481) − 12 (Capital Federal, 2 años). Las otras
recurrencias son solo tablas.

Límites: 450 nodos, 240 min de lluvia, 5 isócronas por nodo, 3 nodos anteriores. Los nodos tienen
que estar numerados en forma contigua y ordenados de aguas arriba a aguas abajo.

### 2.3 Cómo se usaba el sistema antiguo

1. **Al arrancar**, `RACIONAL.EXE` pedía el archivo `D`, si se quería un diámetro mínimo, la
   cantidad de nodos, la duración de la lluvia y el nodo desde el cual procesar.
2. **Leía** `DATOS`, `MTR` y `LLUVIA`.
3. **Para cada nodo** mostraba Qmáx y T Qmáx, y preguntaba en pantalla el tipo de conducto y la
   cantidad, el n de Manning y las dimensiones, con un 0 en la que se quería calcular.
4. **Mostraba** sección, tirante y velocidad, y preguntaba "¿ACEPTA ESTOS RESULTADOS?".
   - Con S calculaba el retardo, grababa en `TMP` y `PRT` y pasaba al nodo siguiente.
   - Con N se podía rehacer ese nodo o volver a uno anterior.
5. **Imprimía** después las planillas con `PLD.EXE` (datos) y `PLR.EXE` (resultados).

### 2.4 Carpetas encontradas

| Carpeta | Contenido |
|---|---|
| `RACIONAL/` | Instalación en uso con la obra **Urbanización Haras**: 99 nodos en `DATOS`, `IZQ`, `PRT` y `TMP`, pero el `MTR` es de otra versión de la red (62 nodos). La red correcta sale de la columna "tramo" del `IZQ` |
| `Racional Programa Original/Racional/` | Los mismos programas con un ejemplo de 5 nodos |
| `Racional subrutinas/` | Carpeta del programador: código fuente, `RACION-2.EXE`, `IZQ.EXE`, la obra **Esmeraldas – Cuenca V – Quebrada 6** (archivos `*6`, `*63`, 41 caños circulares, lluvia I = 42,88 · d^-0,31 · I(24h)) y planillas de Lotus 1-2-3 (`*.WK1`) |

En Esmeraldas se usó un diámetro mínimo de 0,60 m, que no queda grabado en ningún archivo.

---

## 3. Los dos métodos de cálculo

> **Estado actual:** el sistema nuevo calcula solo el método variable en el tiempo (el de `RACIONAL.EXE`).
> El método de áreas fijas se describe acá como análisis de `Libro1.xlsx`, pero ya no está en la app.

Los dos usan **Q = C · A · I / 360**. La diferencia está en **qué A y qué I** se usan.

| | Método de áreas fijas (clásico) | Método variable en el tiempo (hidrograma) |
|---|---|---|
| Dónde se usa | `Libro1.xlsx` | Sistema antiguo y sistema nuevo |
| Área A | **Fija**: suma de todas las áreas aguas arriba | **Variable**: A(t), el área que ya aporta en el minuto t |
| Intensidad I | **Una sola**: I(Tc), con Tc el mayor tiempo acumulado | **Variable**: I(t) para cada duración t |
| Cálculos por nodo | 1 | 240 (t = 1…240 min), se toma el mayor |
| Tiempo de viaje | Se suma al Tc | Corre en el tiempo el aporte del nodo anterior |
| Resultado | Siempre ≤ al del hidrograma | Siempre ≥ al del clásico |

**I depende del tiempo en los dos**: una lluvia más larga es menos intensa. Lo que cambia es A.

### 3.1 Método de áreas fijas (clásico)

Por nodo:

1. **A** = área propia + áreas acumuladas de los nodos anteriores.
2. **Tc** = máx(Tc propio, Tc del anterior + Tv del tramo del anterior).
3. **I** = I(Tc).
4. **Q** = C · A · I / 360.

La idea es que la lluvia crítica dura justo lo necesario para que toda la cuenca aporte a la vez.

### 3.2 Método variable en el tiempo (hidrograma)

Por nodo, de aguas arriba hacia aguas abajo:

1. **Área de la subcuenca propia minuto a minuto**: C·A(t), para t = 1…240. Vale 0 hasta el
   T inicio, crece en línea recta hasta el Tc y ahí queda constante.
2. **Aporte de aguas arriba**: suma C·A(t) acumulado de cada nodo anterior, **corrido en el tiempo**
   por el retardo TR de su tramo: C·A(t) += C·A_anterior(t − TR).
3. **Caudal para cada duración**: Q(t) = C·A(t) · I(t) / 360.
4. **Máximo**: Qmáx = mayor Q(t), y **T Qmáx** es el minuto en que ocurre (la duración crítica). Nunca
   es menor que el Qmáx de los nodos anteriores.
5. **Dimensionamiento** con Manning para Qmáx → velocidad V.
6. **Retardo del tramo**: TR = (L / V) / 60, redondeado a minutos enteros. Lo que se pierde al
   redondear (en segundos) se arrastra al nodo siguiente.
7. **Sumidero**: el máximo de la subcuenca propia sola, en l/s.

Hay dos efectos que compiten: **A(t) sube** (con más tiempo llega agua de más lejos) e **I(t) baja**
(la lluvia larga es menos intensa). Su producto tiene un pico, y el método lo busca.

### 3.3 Ejemplo donde difieren

```
[Nodo 1] ── caño, 20 min de viaje ──► [Nodo 2] ──► salida
 2 ha, Tc = 30 min (lejos, lenta)       2 ha, Tc = 10 min (cerca, rápida)
```

Con C = 0,6, tiempo de entrada 5 min y la lluvia I = 343 · d^(-0,481) − 12.

**Áreas fijas** para el nodo 2: A = 4 ha; Tc = máx(10, 30 + 20) = 50 min; I(50) = 40,25 mm/h;
Q = 0,6 · 4 · 40,25 / 360 = **0,268 m³/s**.

**Variable en el tiempo** para el nodo 2 (el aporte del nodo 1 llega corrido 20 min: empieza a los 25
y se completa a los 50):

| t (min) | Área propia | Área que llega del nodo 1 | A(t) total | I(t) (mm/h) | Q (m³/s) |
|---|---|---|---|---|---|
| 5 | 0 | 0 | 0 | 146,16 | 0 |
| 8 | 1,2 | 0 | 1,2 | 114,16 | 0,228 |
| **10** | **2,0** | **0** | **2,0** | **101,32** | **0,338 ← máximo** |
| 15 | 2,0 | 0 | 2,0 | 81,24 | 0,271 |
| 20 | 2,0 | 0 | 2,0 | 69,19 | 0,231 |
| 30 | 2,0 | 0,4 | 2,4 | 54,80 | 0,219 |
| 40 | 2,0 | 1,2 | 3,2 | 46,17 | 0,246 |
| 50 | 2,0 | 2,0 | 4,0 | 40,25 | 0,268 ← valor de áreas fijas |
| 60 | 2,0 | 2,0 | 4,0 | 35,86 | 0,239 |

El método de áreas fijas **subestima un 26 %**: la subcuenca propia, grande y rápida, sola y con una
lluvia corta, genera más caudal que toda la cuenca con la lluvia larga. El valor de áreas fijas es
siempre un punto de la curva (la fila de t = 50), por eso el método variable en el tiempo nunca da
menos. Los dos coinciden cuando el pico cae justo en el momento en que aporta toda el área (en este
ejemplo, el nodo 1 solo: 0,183 m³/s en t = 30 min con los dos).

### 3.4 Los datos de Libro1.xlsx

| Nodo | Áreas fijas, Tv = 33 min (hoja `Datos`) | Variable en el tiempo, Tv = 33 min | Variable en el tiempo, L = 1 m (hoja `MUR`) |
|---|---|---|---|
| 1 | 0,10 (Tc 8) | 0,095 (t 8) | 0,10 (t 8) |
| 2 | 0,14 (Tc 15) | 0,135 (t 15) | 0,14 (t 15) |
| 3 | 0,12 (Tc 48) | 0,135 (t 48) | 0,24 (t 15) |
| 4 | 0,18 (Tc 81) | 0,203 (t 25) | 0,38 (t 25) |
| 5 | 0,14 (Tc 15) | 0,135 (t 15) | 0,14 (t 15) |
| 6 | 0,24 (Tc 114) | 0,275 (t 58) | 0,66 (t 20) |

La hoja `MUR` es una salida con el formato del sistema antiguo, calculada con caños de 1 m, es decir,
retardo casi cero. La gran diferencia entre `MUR` y `Datos` se debe sobre todo al **tiempo de viaje**
(0 contra 33 min por tramo), no al método.

---

## 4. Variables: cuáles se cargan, cuáles son constantes y cuáles se calculan

### 4.1 Se cargan (modificables)

**Por obra**

| Variable | Valor habitual |
|---|---|
| Curva de lluvia a, b, c (I = a · d^b − c) o tabla por recurrencia | 343; −0,481; 12 (2 años) |
| Duración máxima de lluvia analizada | 240 min |
| Tiempo de viaje: L/V o constante | L/V |
| Tv constante (si se elige "constante") | 3 min |
| Tiempo de entrada por defecto | 5 min |
| Diámetro mínimo | 0 (sin mínimo) |
| Paso de diámetros comerciales | 0,10 m |

**Por nodo**

| Variable | Tipo |
|---|---|
| Nodo, nodos de los que recibe | Fijo (arma la red) |
| L (m) | Fijo |
| T inicio, Tc, A, C (o varias isócronas) | Fijos; a partir de ellos se arma A(t), que **varía con el tiempo** |
| Tipo (C/R/T), N° conductos, n | Fijos |
| Pendiente, D, B, tirante, talud | Las cargadas son fijas; **la que queda vacía se calcula** |
| H1 | Solo se informa |
| V fija (m/s), Tv fijo (min) | Opcionales. Imponen el tiempo de viaje del tramo, como la columna Vesc de Libro1. Si están vacías, la velocidad sale del caño |

Si un dato queda vacío, la app usa un valor por defecto (n = 0,013, N° = 1, tipo C, parámetros de la
obra) y **siempre avisa** cuál usó. Un C vacío con área cargada vale 0, y también se avisa porque esa
subcuenca deja de aportar.

### 4.2 Constantes del código (iguales al sistema antiguo)

Están en `racional/core/constantes.py`. Se muestran como información en la hoja `Obra` y en la
pantalla de parámetros, pero no se leen del Excel: un valor mal cargado cambiaría todos los resultados
sin que se note.

| Constante | Uso |
|---|---|
| 360 | Conversión a m³/s |
| 0,36 | Caudal del sumidero en l/s |
| φ = 1,00507815 (llenado 0,938·D) | Llenado de caudal máximo de un caño circular |
| 0,33528 y 0,43811 | Q y V de Manning con ese llenado |
| 10,294 | Pendiente de un caño trabajando a presión |
| 1 min | Paso de tiempo del cálculo |

### 4.3 Se calculan

| Variable | ¿Varía con el tiempo? |
|---|---|
| A(t), C·A(t) acumulado | **Sí**: una curva de 240 valores |
| I(t) | **Sí**: sale de la curva de lluvia |
| Q(t) | **Sí**: su máximo es Qmáx |
| Qmáx, T Qmáx | No: un valor por nodo (el pico de Q(t)) |
| Dimensión incógnita, tirante, V | No: un valor por nodo |
| Retardo TR | No: un valor por tramo, pero corre en el tiempo la curva aguas abajo |
| Q sumidero | No |
| Áreas fijas: A acumulada, Tc, I(Tc), Q | No: todo fijo |

---

## 5. Problemas encontrados

**En `Libro1.xlsx`**

- En las hojas `A` y `Tc`, la columna del tercer nodo anterior usa `N!$C` en lugar de `N!$D`: con 3
  anteriores, cuenta dos veces el segundo y nunca el tercero.
- En `Tc` se suma el tiempo de viaje del tramo del **nodo actual** (`Datos!H` de la misma fila), cuando
  debería ser el del **nodo anterior**. No se nota porque todos valen 33 min.
- Aplica un único C del nodo a toda el área acumulada, en lugar del C de cada subcuenca.
- Los `VLOOKUP` usan coincidencia aproximada: dependen del orden de las filas y no avisan si
  Tc > 240 min.

**En el sistema antiguo**

- `RACION-2.EXE`: la opción "ecuación de lluvia 2" daría I = 0.
- Haras: el `MTR` no corresponde a los resultados guardados.
- Todo es interactivo por consola, sin forma de repetir una corrida. Imprime directo a LPT1 y usa
  rutas fijas (`c:\1\...`).

## 6. Diferencia en la obra MB (R = 10 años)

**Caso.** La planilla del sistema antiguo (`MB-PLANILLA-MUR-10años.pdf`) da 8,63 m³/s a los 34 min en el nodo
100; el sistema nuevo (`obra_MB.pdf`) daba 13,51 m³/s a los 13 min.

**Causa: faltaban los conductos.** En `obra_MB.pdf` la columna Sección está vacía y el retardo es 0 en los 100
nodos. `RACIONAL.EXE` pedía el conducto de cada nodo **por teclado** (tipo, n, pendiente, dimensiones) y solo
lo guardaba en el archivo `PRT`. Si la obra se importa sin el `PRT`, no hay conducto, no hay velocidad y el
retardo de cada tramo queda en 0: el agua de toda la cuenca llega al mismo tiempo al nodo de salida y los picos
se suman. Por eso el caudal sale mayor (13,51 contra 8,63) y antes (13 min contra 34).

Los datos que sí se importaron estaban bien: los caudales de sumidero de las dos planillas coinciden (nodo 1:
197 l/s en ambas), así que áreas, C y lluvia son iguales.

**Comprobación** con los archivos de `b10/b10`:

| Archivos importados | Nodo 100 | Retardos |
|---|---|---|
| `DATOS`, `MTR`, `LLUVIA10` | 13,5 m³/s a los 13 min | 0 en todos los tramos |
| `DATOS`, `MTR`, `LLUVIA10` y `PRT` | **8,63 m³/s a los 34 min** | Iguales a los del `TMP` |

Con el `PRT`, los 100 nodos coinciden con el sistema antiguo en Qmáx, TQmáx, retardo y en los 240 valores de
A(t) del `TMP`.

**Diferencias de centésimos.** Antes de este análisis quedaban diferencias de hasta 0,02 m³/s (8,62 o 8,65
contra 8,63). Venían de dos detalles del Fortran que ahora se emulan:

1. Las variables `AC`, `AUX` y `Q` de `RCNL12.FOR` son `REAL` (precisión simple). Por ejemplo 0,95 / 5 · 0,5 =
   0,095 queda 0,0949999 y el `TMP` lo graba 0,09, no 0,10.
2. Al grabar el `TMP` con formato F8.2, los valores menores que 0,01 (por ejemplo 0,008) se graban 0,00.

**Cambios hechos a partir de este caso:**

- La importación marca el `PRT` como **necesario** y avisa si falta.
- Arriba de las pestañas aparece un aviso en rojo cuando hay tramos sin conducto.
- Al importar con el `PRT`, se informa si el resultado coincide con el del sistema antiguo.
- El archivo `D` indica con qué lluvia se hizo la corrida, y esa queda seleccionada.

**Fórmula de la lluvia del encabezado.** La planilla original de MB dice I = 459,9 · d^−0,424 − 25,6 (R = 10 años),
que es la curva R = 10 de la hoja LLUVIA de Libro1. Pero el archivo `LLUVIA10` con el que se calculó responde
exactamente a otra fórmula, I = 649,41 · d^−0,619 (se recupera de la tabla sin error). Los caudales de la planilla
salen de `LLUVIA10`; el encabezado era solo texto. El sistema nuevo arma el encabezado con la fórmula de la curva
realmente usada.
