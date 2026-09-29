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

| Botón | Qué hace |
|---|---|
| Nueva | Carga el ejemplo de `Libro1.xlsx` (6 nodos) |
| Abrir Excel | Carga una planilla de obra (ver punto 4) |
| Importar sistema viejo | Carga los archivos del sistema antiguo (`DATOS`, `MTR`, `LLUVIA…`, `IZQ`, `TTL`, `PRT`) |
| Guardar Excel | Descarga la obra editada como planilla |
| Calcular | Calcula todos los nodos |
| Descargar resultados | Planilla de resultados (.xlsx) |
| PDF | Planillas de datos y resultados para imprimir |

| Pestaña | Contenido |
|---|---|
| Datos | Tabla editable de nodos. La celda punteada es la incógnita. El botón ⋯ edita varias isócronas |
| Lluvia y parámetros | Fórmula de lluvia, gráfico I(d), tiempo de viaje, tiempo de entrada, diámetro mínimo |
| Resultados | Método variable en el tiempo y método de áreas fijas lado a lado, con la diferencia en %. Clic en una fila → hidrograma |
| Hidrograma | Curva Q(t) del nodo, con el máximo marcado y el punto del método de áreas fijas |

La obra en edición se guarda en el navegador y se recupera al volver a abrir la página.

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
| Fórmula I = a·d^b − c | Hoja `Obra` (por defecto 343; −0,481; 12, Capital Federal, 2 años) |
| Tabla por minuto | Hoja `Lluvia`, con una columna por recurrencia (R=2, R=5, …) |
| Elegir recurrencia | "Recurrencia" en la hoja `Obra` indica qué columna de la tabla usar |

### 3.4 Tiempo de viaje en los caños

| Modo | Tiempo de viaje |
|---|---|
| `L/V` (como el sistema antiguo) | Largo / velocidad del conducto dimensionado, redondeado a minutos. Lo que se pierde al redondear se arrastra al nodo siguiente |
| `constante` | El mismo valor para todos los tramos (por ejemplo, 3 min) |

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

## 4. Planilla Excel nueva

Se puede generar con `python -m racional plantilla obra.xlsx`. Los nombres de hojas y columnas no
distinguen mayúsculas ni acentos.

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
| Recurrencia (columna de la hoja Lluvia) | primera columna |
| Fórmula lluvia a, b, c | 343; −0,481; 12 (se usa si no hay hoja `Lluvia`) |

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
| `Resultados` | Por nodo: A acumulada, Qmáx, T Qmáx, pendiente, n, sección, tirante, V, presión, sumidero (l/s), retardo, avisos. Formato de la planilla del sistema antiguo | Variable en el tiempo |
| `Clásico` | A acumulada, C equivalente, Tc, I(Tc), Q, sección, Tv | Áreas fijas |
| `Comparación` | Q de los dos métodos y diferencia en % | Ambos |
| `Hidrogramas` | Q(t) de cada nodo para t = 1…240 e I(t) | Variable en el tiempo |

El PDF (`--pdf` o botón PDF) trae la planilla de datos y la de resultados, como imprimían `PLD.EXE` y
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

Las pruebas (`.venv\Scripts\python -m pytest`, 28 pruebas) recalculan las corridas guardadas del
sistema antiguo:

| Obra | Nodos | Resultado |
|---|---|---|
| Haras | 99 (canales trapeciales) | Coinciden Qmáx, T Qmáx, retardo, velocidad, tirante y sumidero. Un empate numérico en el nodo 99 (2,6355 contra 2,6353), por la precisión simple del Fortran |
| Esmeraldas | 41 (caños circulares) | Coinciden todos los valores |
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
