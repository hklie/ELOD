# ELOD - Sistema de Rating ELO para Torneos de Scrabble Duplicada

**Versión 1.3.2 — Diciembre 2026**

ELOD es un calculador de ratings diseñado para **torneos de Scrabble Duplicada** organizados bajo el marco de FILE (Federación Internacional de Léxico en Español). Procesa resultados de torneos desde archivos de texto, bases de datos Microsoft Access, páginas HTML, hojas de cálculo Excel e imágenes, y calcula y hace seguimiento de los ratings ELO de los jugadores a lo largo del tiempo.

---

## Tabla de Contenidos

1. [Descripción General](#descripción-general)
2. [Rankings (Internacional, EE. UU., ...)](#rankings-internacional-ee-uu-)
3. [Archivos de Entrada](#archivos-de-entrada)
4. [Cómo Agregar Resultados de Torneos](#cómo-agregar-resultados-de-torneos)
5. [Cómo Ejecutar el Programa](#cómo-ejecutar-el-programa)
6. [Resultados y Archivos de Salida](#resultados-y-archivos-de-salida)
7. [Estructura del Proyecto](#estructura-del-proyecto)
8. [Cálculo ELO](#cálculo-elo)
9. [Licencia](#licencia)
10. [Colaboradores](#colaboradores)
11. [Historial de Versiones](#historial-de-versiones)

---

## Descripción General

ELOD procesa resultados de torneos de múltiples eventos a lo largo de varios años, comparando cada par de jugadores por su posición en el ranking y calculando cambios en el rating ELO basados en factores K ajustados por experiencia. Produce archivos CSV de ranking por torneo y un libro Excel consolidado que muestra la progresión de cada jugador.

Los ratings ELOD correspondientes a jugadores de la **Copa FILE** se calculan automáticamente a partir de cada partida mundial de duplicada. Desde el Mundial 2026 (Playa del Carmen, México), los resultados también pueden leerse de una única hoja de clasificación en la que cada categoría (Copa Mundial, Copa FILE, Sub-21) se evalúa como un grupo de jugadores independiente.

### Características Principales

- Cálculo de ratings ELO a partir de rankings de torneos
- Soporte para formatos `.txt`, `.mdb`, `.accdb`, `.html`/`.htm`, `.xlsx` (hojas multi-categoría) e imágenes (`.jpeg`, `.png`)
- Factor K basado en experiencia: mayor ajuste para jugadores nuevos
- Sistema de alias de nombres para unificar variaciones de ortografía y acentos
- Exclusión de jugadores fallecidos del ranking final
- Seguimiento progresivo: libro Excel con deltas ELO por torneo
- Sistema de manifiestos para organizar torneos cronológicamente
- Auto-inicialización de nuevos jugadores con un rating por defecto configurable
- Control de calidad previo (`check_new_tournament.py`) que detecta alias faltantes, duplicados y jugadores nuevos antes de actualizar los ratings

---

## Rankings (Internacional, EE. UU., ...)

ELOD puede mantener varios rankings independientes. Cada uno vive en su propia carpeta dentro de `data/` y genera sus propios resultados en `output/`:

| Ranking | Carpeta de datos | Resultados |
|---------|------------------|------------|
| Internacional (FILE) | `data/internacional/` | `output/internacional/elod_progresivos.xlsx` |
| Estados Unidos | `data/usa/` | `output/usa/elod_progresivos.xlsx`, `output/usa/elod_ranking.pdf` |

Cada carpeta de ranking tiene la misma estructura (carpetas por año con `torneos_AAAA.manifiesto`, archivos opcionales de alias/países/nombres/fallecidos) más un `ranking.cfg`:

```
nombre = Estados Unidos
titulo = Elo Duplicada - Ranking Estados Unidos
roster = jugadores_usa.xlsx        # opcional: universo de jugadores del ranking
columna_ubicacion = Club           # columna del roster que se muestra como ubicación
columna_pais = Pais Origen         # columna del roster con el país de origen
pdf = si                           # generar también una tabla en PDF
```

- **Mismo método en todos los rankings:** todos los jugadores empiezan con 2075 y se actualizan torneo a torneo con la misma fórmula ELO.
- **Ausentes y abandonos:** un jugador con 0 puntos en una partida se evalúa considerando todo el torneo:
  - 0 puntos en **todas** las partidas del torneo → no se presentó, no se evalúa (siempre es así en torneos de una sola partida).
  - Puntos en **otra** partida del mismo torneo → abandono: cuenta como **último** en esa partida, en su grupo habitual (Copa Mundial o Copa FILE). Los jugadores de Copa FILE no se cuentan en la partida 3 del Mundial, que la Copa FILE no juega.
  - Puntos en la misma partida con otra inscripción → inscripción duplicada, se ignora.
  - Fuera de los Mundiales no hay Copa FILE: quien abandona a mitad de partida se ordena con todos por puntos.
  - En un Mundial la categoría es fija para todo el evento: un jugador de Copa FILE con un puntaje suelto en rondas tardías se sigue evaluando en Copa FILE, por su puntaje en la ronda 15.
  - Las fuentes de base de datos, HTML y hoja de cálculo se procesan automáticamente; en los resultados `.txt`, los abandonos van al final y los ausentes no se incluyen. Un jugador que figura en ambos grupos de la misma partida se evalúa una sola vez, con el resultado completo.
- **Eliminar una entrada inválida:** en `jugadores_all.alias`, asígnela a `-` (p. ej. `- = Graciela`). La entrada se elimina de todas las partidas donde aparece y nadie se evalúa contra ella.
- **Roster:** si un ranking lo define (una hoja con la columna `Jugador`), solo se evalúan esos jugadores. Los nombres se comparan sin acentos, mayúsculas ni espacios, y cualquier otro nombre en un archivo de resultados se ignora con un aviso. El roster también aporta los nombres a mostrar y las ubicaciones.
- **Archivos de resultados:** conserve la imagen/archivo original como referencia, agregue un `.txt` solo con los jugadores del ranking en orden de clasificación y liste el `.txt` en el manifiesto del año. Las notas de la transcripción (jugadores excluidos, fechas aproximadas) van como comentarios `#` en el manifiesto.
- **Agregar un ranking nuevo** (ej. Argentina o Venezuela): cree `data/argentina/` con un `ranking.cfg`, un roster opcional y carpetas por año, y ejecute `python regenerate_all.py`. No hace falta cambiar el código.

Comandos útiles:

```bash
python regenerate_all.py                    # todos los rankings
python regenerate_all.py --ranking usa      # un solo ranking
python regenerate_all.py -r usa --mostrar   # y mostrar la tabla final en la consola
python check_new_tournament.py --ranking usa data/usa/2026/Nacional_Duplicada_Saint_Petersburg_2026.txt
```

---

## Archivos de Entrada

Todos los datos de entrada se encuentran en `data/`, en una carpeta por ranking (ver [Rankings](#rankings-internacional-ee-uu-)), organizados por año. Los ejemplos siguientes usan el ranking internacional.

### 1. Archivos de Torneos

Contienen los resultados del torneo — nombres de jugadores ordenados por clasificación final (1er lugar primero).

| Formato | Extensión | Descripción |
|---------|-----------|-------------|
| Texto | `.txt` | Un nombre de jugador por línea, en orden de clasificación |
| Access DB | `.mdb`, `.accdb` | Base de datos Microsoft Access generada por **DupMaster** (el programa utilizado para gestionar torneos de Duplicada), con tablas `Jugadores` y `Relaciones`. |
| HTML | `.html`, `.htm` | Página HTML de clasificación exportada por **DupMaster** (ej., `Clasificacion.html`). No requiere dependencias externas. |
| Imagen | `.jpeg`, `.png` | Resultados escaneados (procesados vía OCR; un archivo `.txt` con el mismo nombre tiene prioridad) |
| Hoja de cálculo | `.xlsx` | Hoja de clasificación multi-categoría (ej., Mundial) con columnas `Etiqueta`, `Jugador` y por partida `P1_Total`/`P1_Pct`, `P2_*`, ... Cada línea del manifiesto selecciona una partida de una categoría: `archivo.xlsx \| Etiqueta \| partida` (ver abajo). |

**Ejemplo de archivo de texto** (`Europeo_2025.txt`):
```
SergeEmig
AntonioAlvarez
CarlosGarcia
MarinaColson
ArantxaDelgado
```

**Tablas de base de datos Access:**

| Tabla | Columnas | Propósito |
|-------|----------|-----------|
| `Jugadores` | `Indice`, `Nombre`, `Acronim` | Información de jugadores |
| `Relaciones` | `Jugador`, `Ronda`, `PuntuacionAcumulada` | Puntuaciones por ronda |

**Ubicación:** `data/internacional/AAAA/` (ej., `data/internacional/2025/Europeo_2025.txt`)

### 2. Manifiesto de Torneos (`.manifiesto`)

El manifiesto es la lista maestra que indica a ELOD qué torneos procesar y en qué orden. Cada entrada de torneo tiene una línea de fecha seguida de uno o más archivos de torneo.

**Formato:**
```
DD-MM-AAAA  # Nombre del Evento
archivo_torneo1.txt
archivo_torneo2.mdb
```

**Ejemplo** (`data/internacional/torneos_all.manifiesto`):
```
1-08-2025 # Europeo Murcia 2025
2025/Europeo_2025.txt

01-11-2025  # Mundial Santiago de Chile 2025
2025/Duplicada Mundial 1 - 2025.accdb
2025/Duplicada Mundial 2 - 2025.accdb
2025/Duplicada Mundial 3 - 2025.accdb
```

**Entradas de hoja de cálculo (`.xlsx`)**: seleccionan una partida de una categoría (`Etiqueta`) con `archivo | Etiqueta | partida`. El número de partida cuenta solo las columnas `P*` donde esa categoría tiene resultados; por eso las partidas 1 y 2 de Copa FILE y Sub-21 se leen de `P2_*` y `P3_*`. Los jugadores se ordenan por `P*_Pct` (o `P*_Total`) y cada categoría se evalúa como un grupo independiente:

```
15-11-2026 # Mundial Playa del Carmen México 2026
Duplicada_Mundial_2026_Clasificacion.xlsx | Copa Mundial | 1
Duplicada_Mundial_2026_Clasificacion.xlsx | Copa Mundial | 2
Duplicada_Mundial_2026_Clasificacion.xlsx | Copa FILE | 1
Duplicada_Mundial_2026_Clasificacion.xlsx | Sub-21 | 1
...
```

Para listar las categorías y partidas de una hoja: `python xlsx_reader.py archivo.xlsx [Etiqueta [partida]]`.

Cada año también tiene su propio manifiesto en `data/internacional/AAAA/torneos_AAAA.manifiesto`. El script `regenerate_all.py` los combina en `data/internacional/torneos_all.manifiesto`.

### 3. Archivo de Alias de Jugadores (`.alias`)

Mapea variantes de ortografía, acentos y formatos de nombre a un único nombre canónico.

**Ubicación:** `data/internacional/jugadores_all.alias`

**Formato:**
```
# nombre_canónico = alias1, alias2, ...
AiranPérez = AiranPerez
XavierPiqué = XaviPiqué
JoséGonzález = GONZALEZ,José; GONZALEZ,J
```

### 4. Archivo de Jugadores Fallecidos

Los jugadores listados aquí son excluidos del ranking final (pero se incluyen en los cálculos ELO).

**Ubicación:** `data/internacional/jugadores_fallecidos.txt`

```
FreddyRamírez
EnriqueCortés
MarthaGalindo
```

### 5. Archivo de Nombres de Display

Nombres de visualización personalizados para jugadores con apellidos compuestos que el algoritmo automático no puede separar correctamente.

**Ubicación:** `data/internacional/nombres_display.txt`

```
DavidLozanoGaray = LOZANO GARAY, David
MaríaMartaGismondi = GISMONDI, María Marta
MaríadeArcos = DE ARCOS, María
```

### 6. Archivo de Ratings Iniciales (`.elod`) — Opcional

Si desea comenzar con ratings preexistentes en lugar de auto-inicializar a todos, proporcione un archivo `.elod` con columnas separadas por tabulaciones/espacios:

```
NombreJugador    ELO    Partidas    Torneos    UltimoTorneo
Alice            1800   0           0          -
Bob              1750   50          10         torneo5.txt
```

---

## Cómo Agregar Resultados de Torneos

Esta sección explica el flujo de trabajo paso a paso para incorporar resultados de un nuevo torneo.

### Paso 1: Preparar el Archivo del Torneo

- Si tiene un **ranking en texto**, cree un archivo `.txt` con un nombre de jugador por línea en orden de clasificación final (1er lugar en la primera línea). Use CamelCase sin espacios (ej., `CarlosGarcia`, `XavierPiqué`).
- Si tiene una **base de datos Microsoft Access** (`.mdb` o `.accdb`) generada por **DupMaster**, colóquela tal cual en la carpeta del año. DupMaster es el programa utilizado para gestionar torneos de Duplicada y exporta los resultados como bases de datos Access (así como páginas HTML de clasificación).
- Si solo tiene una **foto/escaneo** de los resultados (`.jpeg` o `.png`), coloque la imagen en la carpeta del año. Para mejores resultados, cree también un archivo `.txt` con el mismo nombre base como transcripción manual (ELOD preferirá el `.txt` sobre el OCR).
- Si tiene una **hoja de clasificación** (`.xlsx`) con una columna `Etiqueta` (categoría) y columnas por partida (`P1_Total`, `P1_Pct`, `P2_*`, ...), colóquela tal cual en la carpeta del año y agregue una línea al manifiesto por cada partida de cada categoría (ver las entradas de hoja de cálculo en la sección del manifiesto).

### Paso 2: Colocar el Archivo en la Carpeta del Año Correcto

Coloque el archivo bajo `data/internacional/AAAA/`, donde `AAAA` es el año del torneo. Por ejemplo:

```
data/internacional/2025/Europeo_2025.txt
```

### Paso 3: Actualizar el Manifiesto del Año

Abra el archivo de manifiesto del año en `data/internacional/AAAA/torneos_AAAA.manifiesto` y agregue una entrada para el nuevo torneo:

```
DD-MM-AAAA  # Nombre del Evento
nombre_archivo.txt
```

Para torneos de múltiples partes (ej., un Campeonato Mundial con 3 sesiones), liste todos los archivos bajo la misma línea de fecha:

```
01-11-2025  # Mundial Santiago de Chile 2025
Duplicada Mundial 1 - 2025.accdb
Duplicada Mundial 2 - 2025.accdb
Duplicada Mundial 3 - 2025.accdb
```

### Paso 4: Verificar Nuevos Nombres de Jugadores

Si algún nombre de jugador es una variante nueva de un jugador existente (diferentes acentos, diferente ortografía), agregue una entrada de alias en `data/internacional/jugadores_all.alias`:

```
NombreCanónico = NuevaVariante
```

También puede ejecutar el programa con la opción `--check-names` para auto-detectar posibles duplicados.

### Paso 5: Regenerar Todos los Resultados

Ejecute el script de regeneración (ver [Cómo Ejecutar el Programa](#cómo-ejecutar-el-programa) a continuación).

---

## Cómo Ejecutar el Programa

### Opción A: Ejecutable de Windows (Recomendado para usuarios de Windows)

No requiere instalación — solo descargue y ejecute.

1. Vaya a la página de [Releases](../../releases) y descargue el último archivo `elod-windows-vX.X.X.zip`
2. Descomprima el archivo en una carpeta de su computadora (ej., `C:\ELOD`)
3. Coloque sus archivos de torneo en las carpetas `data/internacional/AAAA/` (ej., `data/internacional/2025/`)
4. Actualice el manifiesto del año en `data/internacional/AAAA/torneos_AAAA.manifiesto`
5. Haga doble clic en **`run_elod.bat`** para procesar todos los torneos
6. Los resultados aparecerán en la carpeta `output/`

También puede ejecutar `elod.exe` directamente desde la línea de comandos:
```cmd
elod.exe --data-path data --output-path output
```

### Opción B: Ejecutar desde el Código Fuente en Python

#### Requisitos Previos

Necesita tener instalado lo siguiente en su computadora:

1. **Python 3.7 o superior** — Descárguelo desde [python.org](https://www.python.org/downloads/) e instálelo. Durante la instalación en Windows, marque la casilla que dice "Add Python to PATH".

2. **mdbtools** (solo necesario si procesa archivos `.mdb`):
   ```bash
   # En Ubuntu/Debian Linux:
   sudo apt-get install mdbtools

   # En macOS con Homebrew:
   brew install mdbtools
   ```

3. **Dependencias de Python:**
   ```bash
   pip install -r requirements.txt
   ```

#### Obtener el Código

Descargue o clone la carpeta del proyecto en su computadora. Abra una terminal (Símbolo del sistema en Windows, Terminal en macOS/Linux) y navegue a la carpeta del proyecto:

```bash
cd ruta/a/elod
```

### La Forma Fácil: Regenerar Todo

La forma más sencilla de ejecutar el programa es usar `regenerate_all.py`, que lee todos los manifiestos por año, los combina y produce todos los archivos de salida:

```bash
python regenerate_all.py
```

Esto hará lo siguiente:
1. Buscará cada carpeta de ranking dentro de `data/` (`internacional`, `usa`, ...)
2. Para cada una, leerá sus manifiestos de año y generará su manifiesto combinado (`data/<ranking>/torneos_all.manifiesto`)
3. Procesará todos los torneos en orden cronológico
4. Producirá el libro Excel (y la tabla PDF, si está configurada) en `output/<ranking>/`

**Opciones:**
```bash
# Solo regenerar el manifiesto combinado (omitir procesamiento ELO):
python regenerate_all.py --manifest-only

# Especificar rutas personalizadas:
python regenerate_all.py --data-path data --output-path output
```

### Verificar un Torneo Nuevo Antes de Regenerar (recomendado)

Cada vez que agregues un torneo nuevo, ejecuta primero `check_new_tournament.py`
para detectar errores antes de actualizar los ELOs. **No modifica ningún archivo de salida**; solo informa.

```bash
# Detecta automáticamente los archivos nuevos (presentes en un manifiesto de año
# pero aún no en data/internacional/torneos_all.manifiesto):
python check_new_tournament.py

# O verifica un archivo específico:
python check_new_tournament.py "data/internacional/2026/Duplicada_Austral_2026.txt"
```

Realiza control de calidad (QC) y reporta:
1. **ERROR** — un jugador aparece dos veces en la planilla (tras resolver alias).
2. **ERROR** — un nombre "nuevo" es una variante de acento/mayúsculas de un jugador
   existente (falta un alias → crearía un duplicado).
3. **ADVERTENCIA** — un nombre nuevo se parece mucho a uno existente (posible typo).
4. **ADVERTENCIA** — un jugador nuevo no tiene país asignado en `jugadores_pais.txt`.
5. Lista los **jugadores nuevos** (primera aparición) y muestra una vista previa
   del ELO **antes vs. después** (planilla del torneo y top 15).

El script termina con código distinto de cero si hay errores. Cuando el reporte
esté limpio, ejecuta `python regenerate_all.py` para actualizar los ELOs.

### Ejecutar Componentes Individuales

**Procesar torneos desde un manifiesto:**
```bash
python elod.py \
  --manifest data/internacional/torneos_all.manifiesto \
  --aliases data/internacional/jugadores_all.alias \
  --deceased data/internacional/jugadores_fallecidos.txt \
  --output ./output \
  --auto-init
```

**Generar solo el libro Excel:**
```bash
python generate_progressive.py \
  -m data/internacional/torneos_all.manifiesto \
  -a data/internacional/jugadores_all.alias \
  -b data/internacional \
  -d data/internacional/jugadores_fallecidos.txt \
  -n data/internacional/nombres_display.txt \
  -o output/internacional/elod_progresivos.xlsx
```

**Extraer rankings de una sola base de datos Access:**
```bash
python mdb_reader.py torneo.mdb --format clasificacion --output rankings.txt
```

**Verificar posibles nombres de jugadores duplicados:**
```bash
python elod.py \
  --manifest data/internacional/torneos_all.manifiesto \
  --aliases data/internacional/jugadores_all.alias \
  --auto-init --check-names --quiet
```

### Referencia de Argumentos de Línea de Comandos

| Argumento | Corto | Descripción |
|-----------|-------|-------------|
| `--base-path` | `-b` | Directorio base para archivos de datos |
| `--players-file` | `-p` | Archivo de ratings iniciales de jugadores (`.elod`) |
| `--tournaments` | `-t` | Archivos de torneo a procesar (`.txt`, `.mdb`, `.accdb`, `.html`, `.xlsx \| Etiqueta \| partida`, imágenes) |
| `--manifest` | `-m` | Archivo de manifiesto de torneos (alternativa a `--tournaments`) |
| `--output` | `-o` | Directorio de salida para resultados |
| `--auto-init` | `-a` | Auto-inicializar nuevos jugadores desde torneos |
| `--default-elo` | `-e` | ELO por defecto para nuevos jugadores (defecto: 2075) |
| `--aliases` | | Archivo de alias de nombres de jugadores |
| `--deceased` | | Archivo de jugadores fallecidos |
| `--check-names` | | Detectar posibles nombres duplicados |
| `--quiet` | `-q` | Suprimir mensajes de progreso |

### Ejecutar Pruebas

```bash
python test_elod.py
```

---

## Resultados y Archivos de Salida

Todos los archivos de salida se colocan en el directorio `output/`.

### Archivos CSV por Torneo

Para cada torneo procesado, se genera un archivo CSV con el nombre del torneo (ej., `Europeo_2025.csv`). Columnas:

| Columna | Descripción |
|---------|-------------|
| `Posición` | Posición final en el ranking |
| `Jugador` | Nombre del jugador (canónico, con alias aplicados) |
| `ELOD Inicial` | Rating ELO antes de este torneo |
| `Delta ELOD` | Cambio en el rating (+ o -) |
| `ELOD Final` | Rating después de este torneo |
| `N. Oponentes` | Número de oponentes enfrentados |
| `N. Partidas` | Total de partidas jugadas (acumulado) |
| `Último Torneo` | Nombre para mostrar del torneo |

### CSV de Rankings Finales

El archivo `elod_final.csv` (producido por el último torneo procesado) contiene la clasificación general después de todos los torneos. Mismo formato de columnas que arriba. Los jugadores fallecidos se excluyen de este archivo.

### Libro Excel Progresivo

El archivo `elod_progresivos.xlsx` es un libro Excel consolidado que rastrea la progresión ELO de cada jugador a través de todos los torneos:

- **Encabezado institucional** con nombre de FILE, logo y fecha de generación dinámica (en español)
- Orden de columnas: Deltas acumulados, Pos., JUGADOR, País, ELOD Actual (resaltado en amarillo), Último Torneo, N.Oponentes, N.Partidas, seguido de columnas de delta por torneo
- **Encabezados de torneo en vertical** para visualización compacta de muchas columnas
- Fila de conteo de participantes debajo de los encabezados
- Celdas de delta con código de colores (verde para positivo, rojo para negativo)
- Paneles congelados (primeras 3 columnas + primeras 5 filas) para navegación fácil

### Lista de Archivos de Salida (Ejemplo)

```
output/
├── Europeo_2025.csv
├── Duplicada Mundial 1 - 2025.accdb.csv
├── Duplicada Mundial 2 - 2025.accdb.csv
├── Duplicada Mundial 3 - 2025.accdb.csv
├── PartidaBaAs1.csv
├── ...                          (un CSV por torneo)
├── elod_final.csv               (rankings finales generales)
└── elod_progresivos.xlsx        (libro Excel consolidado)
```

---

## Estructura del Proyecto

```
elod/
├── elod.py                  # Clase orquestadora principal
├── elo_math.py              # Fórmulas de cálculo ELO
├── player.py                # Modelo de datos de jugador
├── tournament.py            # Parser de archivos .txt de torneo
├── mdb_reader.py            # Lector de bases de datos Microsoft Access
├── html_reader.py           # Lector de clasificaciones HTML de DupMaster
├── image_reader.py          # Procesamiento OCR de imágenes (opcional)
├── xlsx_reader.py           # Lector de hojas de clasificación multi-categoría (.xlsx)
├── generate_progressive.py  # Genera el libro Excel
├── ranking.py               # Carpetas de ranking, ranking.cfg y rosters
├── pdf_report.py            # Tabla PDF de ratings actuales
├── regenerate_all.py        # Combina manifiestos y regenera toda la salida
├── check_new_tournament.py  # Control de calidad de torneos nuevos
├── test_elod.py             # Suite de pruebas
├── __init__.py              # Exportaciones del paquete
├── requirements.txt         # Dependencias de Python
├── elod.spec                # Spec de PyInstaller para construir el .exe de Windows
│
├── .github/workflows/
│   └── build.yml            # CI/CD: construye elod.exe al hacer push de un tag git
│
├── scripts/
│   └── run_elod.bat         # Lanzador de doble clic para Windows
│
├── data/                    # Datos de torneos, una carpeta por ranking
│   ├── internacional/       # Ranking internacional FILE
│   │   ├── ranking.cfg
│   │   ├── 2022/ ... 2026/  # Carpetas por año con torneos y manifiestos
│   │   ├── torneos_all.manifiesto     # Manifiesto combinado (auto-generado)
│   │   ├── jugadores_all.alias        # Alias de nombres de jugadores
│   │   ├── jugadores_fallecidos.txt   # Lista de jugadores fallecidos
│   │   ├── nombres_display.txt        # Nombres de visualización personalizados
│   │   └── jugadores_pais.txt         # Países de los jugadores
│   ├── usa/                 # Ranking de Estados Unidos
│   │   ├── ranking.cfg
│   │   ├── jugadores_usa.xlsx         # Roster (universo de jugadores de EE. UU.)
│   │   └── 2023/ ... 2026/  # Imágenes originales + .txt solo con jugadores de EE. UU.
│   └── GRIS NARANJA SIN FONDO.png     # Logo de FILE para encabezados Excel/PDF
│
├── output/                  # Resultados generados, una carpeta por ranking
│   ├── internacional/elod_progresivos.xlsx
│   └── usa/elod_progresivos.xlsx, elod_ranking.pdf
│
└── resources/               # Recursos de prueba
    └── FILE/
        ├── game_test.txt
        └── inicio.elod
```

---

## Cálculo ELO

### Fórmula

1. **Probabilidad Esperada de Victoria:**
   ```
   E = (1 + erf(diferencia_rating / 400)) / 2
   ```

2. **Factor K (basado en experiencia):**
   - Jugadores nuevos (< 50 partidas): K = 25
   - Jugadores experimentados (>= 50 partidas): K = 10

3. **Cambio de Rating:**
   ```
   Delta ELO = K x (resultado_real - probabilidad_esperada)
   ```

### Procesamiento de Torneos

En un torneo con N jugadores, cada jugador se compara por pares contra todos los demás jugadores. Un jugador con mejor clasificación "gana" cada comparación por pares. Total de partidas por jugador = N - 1.

**Ejemplo:** En un torneo de 5 jugadores, el jugador en 1er lugar gana 4 comparaciones por pares (contra las posiciones 2-5), mientras que el jugador en 5to lugar pierde 4.

### Constantes de Configuración

| Constante | Valor | Descripción |
|-----------|-------|-------------|
| `K_NEW_PLAYER` | 25 | Factor K para jugadores con < 50 partidas |
| `K_EXPERIENCED` | 10 | Factor K para jugadores con >= 50 partidas |
| `GAMES_THRESHOLD` | 50 | Partidas necesarias para ser "experimentado" |
| `RATING_FACTOR` | 400 | Factor estándar de diferencia de rating ELO |
| `DEFAULT_ELO` | 2075 | Rating por defecto para nuevos jugadores |

---

## Licencia

Licencia MIT

Copyright (c) 2026 FILE (Federación Internacional de Léxico en Español)

Por la presente se concede permiso, libre de cargos, a cualquier persona que obtenga
una copia de este software y de los archivos de documentación asociados (el "Software"),
a utilizar el Software sin restricción, incluyendo sin limitación los derechos a usar,
copiar, modificar, fusionar, publicar, distribuir, sublicenciar y/o vender copias del
Software, y a permitir a las personas a las que se les proporcione el Software a hacer
lo mismo, sujeto a las siguientes condiciones:

El aviso de copyright anterior y este aviso de permiso se incluirán en todas las copias
o partes sustanciales del Software.

EL SOFTWARE SE PROPORCIONA "COMO ESTÁ", SIN GARANTÍA DE NINGÚN TIPO, EXPRESA O
IMPLÍCITA, INCLUYENDO PERO NO LIMITADO A GARANTÍAS DE COMERCIALIZACIÓN, IDONEIDAD
PARA UN PROPÓSITO PARTICULAR Y NO INFRACCIÓN. EN NINGÚN CASO LOS AUTORES O TITULARES
DEL COPYRIGHT SERÁN RESPONSABLES DE NINGUNA RECLAMACIÓN, DAÑO U OTRA RESPONSABILIDAD,
YA SEA EN UNA ACCIÓN DE CONTRATO, AGRAVIO O CUALQUIER OTRO MOTIVO, QUE SURJA DE O EN
CONEXIÓN CON EL SOFTWARE O EL USO U OTRO TIPO DE ACCIONES EN EL SOFTWARE.

---

## Colaboradores

- Héctor Klie
- Enric Hernández
- Horacio Moavro
- Javier Lattuf
- José Luis Rodríguez
- Norma Garza
- Carlos Espinosa
- Luis Carestía
- Erol

---

## Historial de Versiones

| Versión | Fecha | Descripción |
|---------|-------|-------------|
| 1.0 | Febrero 2026 | Lanzamiento público inicial |
| 1.1 | Marzo 2026 | Encabezado Excel con título FILE, logo y fecha dinámica; columnas reordenadas; encabezados de torneo verticales; ELOD Actual resaltado en amarillo; nombres de torneos corregidos (Cuba Scrabble, Panamá, Castellón) |
| 1.2 | Noviembre 2026 | Entrada `.xlsx` de hojas multi-categoría (una línea del manifiesto por partida de cada categoría: `archivo.xlsx \| Etiqueta \| partida`), columnas progresivas por partida de categoría, herramienta de control de torneos nuevos; temporada 2026: Austral Chile, Europeo Montpellier, Andino Cali, Norcenca Costa Rica, Mundial Playa del Carmen |
| 1.3 | Diciembre 2026 | Varios rankings independientes (una carpeta por ranking con `ranking.cfg` y roster opcional), tabla PDF de ratings actuales, nuevo ranking de Duplicada de Estados Unidos (San Antonio 2023, Fort Lauderdale 2024, Nueva York 2025, Saint Petersburg 2026), datos internacionales movidos a `data/internacional/` |
| 1.3.2 | Diciembre 2026 | Los abandonos en torneos de varias partidas cuentan como últimos en lugar de excluirse; categoría Copa FILE fija para todo el Mundial; abandonos a mitad de partida fuera de Mundiales ordenados por puntos; alias `-` para eliminar entradas inválidas |
