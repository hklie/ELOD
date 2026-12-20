# ELOD - ELO Rating System for Duplicate Scrabble Tournaments

**Version 1.3.2 — December 2026**

ELOD is a rating calculator designed for **Scrabble Duplicate tournaments** organized under the FILE (Federacion Internacional de Lexico en Espanol) framework. It processes tournament results from text files, Microsoft Access databases, HTML pages, Excel spreadsheets, and images, then calculates and tracks player ELO ratings over time.

---

## Table of Contents

1. [Overview](#overview)
2. [Rankings (International, USA, ...)](#rankings-international-usa-)
3. [Input Files](#input-files)
4. [How to Add Tournament Results](#how-to-add-tournament-results)
5. [How to Run the Program](#how-to-run-the-program)
6. [Results and Output](#results-and-output)
7. [Project Structure](#project-structure)
8. [ELO Calculation](#elo-calculation)
9. [License](#license)
10. [Contributors](#contributors)
11. [Version History](#version-history)

---

## Overview

ELOD processes tournament results from multiple events over multiple years, comparing each pair of players by their ranking position, and computing ELO rating changes based on experience-adjusted K-factors. It produces per-tournament CSV ranking files and a consolidated Excel workbook that tracks every player's progression.

ELOD ratings corresponding to **Copa FILE** players are automatically calculated from each world duplicate game. Since the 2026 World Championship (Playa del Carmen, México), results can also be read from a single classification spreadsheet in which each category (Copa Mundial, Copa FILE, Sub-21) is rated as its own pool of players.

### Key Features

- Calculate ELO ratings from tournament rankings
- Support for `.txt`, `.mdb`, `.accdb`, `.html`/`.htm`, `.xlsx` (multi-category spreadsheets), and image (`.jpeg`, `.png`) input formats
- Experience-based K-factor: higher adjustment for newer players
- Player name alias system to unify spelling variations and accents
- Exclusion of deceased players from final rankings
- Progressive tracking: an Excel workbook with per-tournament ELO deltas
- Manifest system for organizing tournaments chronologically
- Auto-initialization of new players with a configurable default rating
- Pre-flight QC (`check_new_tournament.py`) that detects missing aliases, duplicates, and new players before updating ratings

---

## Rankings (International, USA, ...)

ELOD can maintain several independent rankings. Each one lives in its own folder under `data/` and produces its own results under `output/`:

| Ranking | Data folder | Results |
|---------|-------------|---------|
| International (FILE) | `data/internacional/` | `output/internacional/elod_progresivos.xlsx` |
| United States | `data/usa/` | `output/usa/elod_progresivos.xlsx`, `output/usa/elod_ranking.pdf` |

Every ranking folder has the same layout (year folders with `torneos_YYYY.manifiesto`, optional alias/country/display/deceased files) plus a `ranking.cfg`:

```
nombre = Estados Unidos
titulo = Elo Duplicada - Ranking Estados Unidos
roster = jugadores_usa.xlsx        # optional: universe of players of this ranking
columna_ubicacion = Club           # roster column shown as location
columna_pais = Pais Origen         # roster column with the country of origin
pdf = si                           # also produce a PDF table
```

- **Same rating method in every ranking:** all players start at 2075 and are updated tournament by tournament with the same ELO formula.
- **No-shows and dropouts:** a player with 0 points in a game is judged across the whole tournament:
  - 0 points in **every** game of the tournament → did not show up, not rated (always the case in single-game tournaments).
  - Points in **another** game of the same tournament → dropout: counted **last** in that game, in his usual group (Copa Mundial or Copa FILE). Copa FILE players are not counted in World Championship game 3, which Copa FILE does not play.
  - Points in the same game under another entry → duplicate registration, ignored.
  - Outside World Championships there is no Copa FILE: a player who stops partway through a game is ranked with everyone by points.
  - In a World Championship the category is fixed for the whole event: a Copa FILE player with a stray late-round score is still rated as Copa FILE, by the round-15 score.
  - Database, HTML and spreadsheet sources are handled automatically; in `.txt` results, list dropouts last and leave no-shows out. A player listed in both groups of the same game is rated only once, with the full result.
- **Removing an invalid entry:** in `jugadores_all.alias`, map it to `-` (e.g. `- = Graciela`). The entry is removed from every game it appears in and nobody is rated against it.
- **Roster:** when a ranking defines one (a spreadsheet with a `Jugador` column), only those players are rated. Names are matched ignoring accents, case and spaces, and any other name in a result file is ignored with a warning. The roster also supplies the display names and locations.
- **Result files:** keep the original image/file for reference, add a `.txt` with only the ranking's players in finishing order, and list the `.txt` in the year manifest. Notes about the transcription (excluded players, approximate dates) go as `#` comments in the manifest.
- **Adding a new ranking** (e.g. Argentina or Venezuela): create `data/argentina/` with a `ranking.cfg`, an optional roster and year folders, then run `python regenerate_all.py`. No code changes are needed.

Useful commands:

```bash
python regenerate_all.py                    # all rankings
python regenerate_all.py --ranking usa      # one ranking
python regenerate_all.py -r usa --mostrar   # and print the final table in the console
python check_new_tournament.py --ranking usa data/usa/2026/Nacional_Duplicada_Saint_Petersburg_2026.txt
```

---

## Input Files

All input data lives under `data/`, in one folder per ranking (see [Rankings](#rankings-international-usa-)), organized by year. The examples below use the international ranking.

### 1. Tournament Files

These contain the tournament results — player names ordered by final ranking (1st place first).

| Format | Extension | Description |
|--------|-----------|-------------|
| Text | `.txt` | One player name per line, in ranking order |
| Access DB | `.mdb`, `.accdb` | Microsoft Access database generated by **DupMaster** (the program used to manage Duplicate tournaments), with `Jugadores` and `Relaciones` tables. |
| HTML | `.html`, `.htm` | HTML classification page exported by **DupMaster** (e.g., `Clasificacion.html`). No external dependencies required. |
| Image | `.jpeg`, `.png` | Scanned results (processed via OCR; a matching `.txt` file takes priority) |
| Spreadsheet | `.xlsx` | Multi-category classification sheet (e.g. World Championship) with columns `Etiqueta`, `Jugador` and per-game `P1_Total`/`P1_Pct`, `P2_*`, ... Each manifest line selects one game of one category: `file.xlsx \| Etiqueta \| game` (see below). |

**Text file example** (`Europeo_2025.txt`):
```
SergeEmig
AntonioAlvarez
CarlosGarcia
MarinaColson
ArantxaDelgado
```

**Access database tables:**

| Table | Columns | Purpose |
|-------|---------|---------|
| `Jugadores` | `Indice`, `Nombre`, `Acronim` | Player information |
| `Relaciones` | `Jugador`, `Ronda`, `PuntuacionAcumulada` | Scores per round |

**Location:** `data/internacional/YYYY/` (e.g., `data/internacional/2025/Europeo_2025.txt`)

### 2. Tournament Manifest (`.manifiesto`)

The manifest is the master list that tells ELOD which tournaments to process and in what order. Each tournament entry has a date line followed by one or more tournament files.

**Format:**
```
DD-MM-YYYY  # Event Display Name
tournament_file1.txt
tournament_file2.mdb
```

**Example** (`data/internacional/torneos_all.manifiesto`):
```
1-08-2025 # Europeo Murcia 2025
2025/Europeo_2025.txt

01-11-2025  # Mundial Santiago de Chile 2025
2025/Duplicada Mundial 1 - 2025.accdb
2025/Duplicada Mundial 2 - 2025.accdb
2025/Duplicada Mundial 3 - 2025.accdb
```

**Spreadsheet (`.xlsx`) entries** select one game of one category (`Etiqueta`) with `file | Etiqueta | game`. The game number counts only the `P*` columns where that category has results, so Copa FILE and Sub-21 games 1 and 2 are read from `P2_*` and `P3_*`. Players are ranked by `P*_Pct` (or `P*_Total`), and each category is rated as a separate pool:

```
15-11-2026 # Mundial Playa del Carmen México 2026
Duplicada_Mundial_2026_Clasificacion.xlsx | Copa Mundial | 1
Duplicada_Mundial_2026_Clasificacion.xlsx | Copa Mundial | 2
Duplicada_Mundial_2026_Clasificacion.xlsx | Copa FILE | 1
Duplicada_Mundial_2026_Clasificacion.xlsx | Sub-21 | 1
...
```

To list the categories and games in a spreadsheet: `python xlsx_reader.py file.xlsx [Etiqueta [game]]`.

Each year also has its own manifest in `data/internacional/YYYY/torneos_YYYY.manifiesto`. The script `regenerate_all.py` combines them into `data/internacional/torneos_all.manifiesto`.

### 3. Player Aliases File (`.alias`)

Maps variant spellings, accents, and name formats to a single canonical name.

**Location:** `data/internacional/jugadores_all.alias`

**Format:**
```
# canonical_name = alias1, alias2, ...
AiranPérez = AiranPerez
XavierPiqué = XaviPiqué
JoséGonzález = GONZALEZ,José; GONZALEZ,J
```

### 4. Deceased Players File

Players listed here are excluded from the final rankings (but are still included in ELO calculations).

**Location:** `data/internacional/jugadores_fallecidos.txt`

```
FreddyRamírez
EnriqueCortés
MarthaGalindo
```

### 5. Display Names File

Custom display names for players with compound surnames that the automatic algorithm cannot split correctly.

**Location:** `data/internacional/nombres_display.txt`

```
DavidLozanoGaray = LOZANO GARAY, David
MaríaMartaGismondi = GISMONDI, María Marta
MaríadeArcos = DE ARCOS, María
```

### 6. Initial Player Ratings File (`.elod`) — Optional

If you want to start from pre-existing ratings instead of auto-initializing everyone, provide a `.elod` file with tab/space-separated columns:

```
PlayerName    ELO    Games    Tourneys    LastTourney
Alice         1800   0        0           -
Bob           1750   50       10          tournament5.txt
```

---

## How to Add Tournament Results

This section explains the step-by-step workflow for incorporating results from a new tournament.

### Step 1: Prepare the Tournament File

- If you have a **text ranking**, create a `.txt` file with one player name per line in final ranking order (1st place on the first line). Use CamelCase with no spaces (e.g., `CarlosGarcia`, `XavierPiqué`).
- If you have a **Microsoft Access database** (`.mdb` or `.accdb`) generated by **DupMaster**, place it as-is in the year folder. DupMaster is the program used to run Duplicate tournaments and it exports results as Access databases (as well as HTML classification pages).
- If you only have a **photo/scan** of the results (`.jpeg` or `.png`), place the image in the year folder. For best results, also create a `.txt` file with the same base name as a manual transcription (ELOD will prefer the `.txt` over OCR).
- If you have a **classification spreadsheet** (`.xlsx`) with an `Etiqueta` column (category) and per-game columns (`P1_Total`, `P1_Pct`, `P2_*`, ...), place it as-is in the year folder and add one manifest line per category game (see the spreadsheet entries example in the manifest section). List the categories and games with `python xlsx_reader.py file.xlsx`.

### Step 2: Place the File in the Correct Year Folder

Put the file under `data/internacional/YYYY/`, where `YYYY` is the year of the tournament. For example:

```
data/internacional/2025/Europeo_2025.txt
```

### Step 3: Update the Year Manifest

Open the year's manifest file at `data/internacional/YYYY/torneos_YYYY.manifiesto` and add an entry for the new tournament:

```
DD-MM-YYYY  # Event Display Name
filename.txt
```

For multi-part tournaments (e.g., a World Championship with 3 sessions), list all files under the same date line:

```
01-11-2025  # Mundial Santiago de Chile 2025
Duplicada Mundial 1 - 2025.accdb
Duplicada Mundial 2 - 2025.accdb
Duplicada Mundial 3 - 2025.accdb
```

### Step 4: Check for New Player Names

If any player names are new variants of existing players (different accents, different spelling), add an alias entry in `data/internacional/jugadores_all.alias`:

```
CanonicalName = NewVariant
```

You can also run the program with the `--check-names` flag to auto-detect potential duplicates.

### Step 5: Regenerate All Results

Run the regeneration script (see [How to Run the Program](#how-to-run-the-program) below).

---

## How to Run the Program

### Option A: Windows Executable (Recommended for Windows Users)

No installation required — just download and run.

1. Go to the [Releases](../../releases) page and download the latest `elod-windows-vX.X.X.zip`
2. Unzip the file to a folder on your computer (e.g., `C:\ELOD`)
3. Place your tournament files in the `data/internacional/YYYY/` folders (e.g., `data/internacional/2025/`)
4. Update the year manifest in `data/internacional/YYYY/torneos_YYYY.manifiesto`
5. Double-click **`run_elod.bat`** to process all tournaments
6. Results will appear in the `output/` folder

You can also run `elod.exe` directly from the command line:
```cmd
elod.exe --data-path data --output-path output
```

### Option B: Running from Python Source

#### Prerequisites

You need the following installed on your computer:

1. **Python 3.7 or higher** — Download from [python.org](https://www.python.org/downloads/) and install it. During installation on Windows, check the box that says "Add Python to PATH".

2. **mdbtools** (only needed if you process `.mdb` files):
   ```bash
   # On Ubuntu/Debian Linux:
   sudo apt-get install mdbtools

   # On macOS with Homebrew:
   brew install mdbtools
   ```

3. **Python dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

#### Getting the Code

Download or clone the project folder to your computer. Open a terminal (Command Prompt on Windows, Terminal on macOS/Linux) and navigate to the project folder:

```bash
cd path/to/elod
```

### The Easy Way: Regenerate Everything

The simplest way to run the program is to use `regenerate_all.py`, which reads all year manifests, combines them, and produces all output files:

```bash
python regenerate_all.py
```

This will:
1. Find every ranking folder under `data/` (`internacional`, `usa`, ...)
2. For each one, read its year manifests and generate its combined manifest (`data/<ranking>/torneos_all.manifiesto`)
3. Process all tournaments in chronological order
4. Produce the Excel workbook (and the PDF table, if configured) in `output/<ranking>/`

**Options:**
```bash
# Only regenerate the combined manifest (skip ELO processing):
python regenerate_all.py --manifest-only

# Specify custom paths:
python regenerate_all.py --data-path data --output-path output
```

### Check a New Tournament Before Regenerating (recommended)

Whenever you add a new tournament, run `check_new_tournament.py` first to catch
mistakes before updating the ELOs. **It never modifies any output file** — it only reports.

```bash
# Auto-detect new files (present in a year manifest but not yet in
# data/internacional/torneos_all.manifiesto):
python check_new_tournament.py

# Or check a specific file:
python check_new_tournament.py "data/internacional/2026/Duplicada_Austral_2026.txt"
```

It performs QC and reports:
1. **ERROR** — a player listed twice in the roster (after alias resolution).
2. **ERROR** — a "new" name that is an accent/case variant of an existing player
   (missing alias → would create a duplicate).
3. **WARNING** — a new name very similar to an existing one (possible typo).
4. **WARNING** — a new player with no country in `jugadores_pais.txt`.
5. Lists the **new players** (first appearance) and shows a **before vs. after**
   ELO preview (tournament roster and top 15).

The script exits non-zero if there are errors. Once the report is clean, run
`python regenerate_all.py` to update the ELOs.

### Running Individual Components

**Process tournaments from a manifest:**
```bash
python elod.py \
  --manifest data/internacional/torneos_all.manifiesto \
  --aliases data/internacional/jugadores_all.alias \
  --deceased data/internacional/jugadores_fallecidos.txt \
  --output ./output \
  --auto-init
```

**Generate the Excel workbook only:**
```bash
python generate_progressive.py \
  -m data/internacional/torneos_all.manifiesto \
  -a data/internacional/jugadores_all.alias \
  -b data/internacional \
  -d data/internacional/jugadores_fallecidos.txt \
  -n data/internacional/nombres_display.txt \
  -o output/internacional/elod_progresivos.xlsx
```

**Extract rankings from a single Access database:**
```bash
python mdb_reader.py tournament.mdb --format clasificacion --output rankings.txt
```

**Check for potential duplicate player names:**
```bash
python elod.py \
  --manifest data/internacional/torneos_all.manifiesto \
  --aliases data/internacional/jugadores_all.alias \
  --auto-init --check-names --quiet
```

### Command-Line Arguments Reference

| Argument | Short | Description |
|----------|-------|-------------|
| `--base-path` | `-b` | Base directory for data files |
| `--players-file` | `-p` | Initial player ratings file (`.elod`) |
| `--tournaments` | `-t` | Tournament files to process (`.txt`, `.mdb`, `.accdb`, `.html`, `.xlsx \| Etiqueta \| game`, images) |
| `--manifest` | `-m` | Tournament manifest file (alternative to `--tournaments`) |
| `--output` | `-o` | Output directory for results |
| `--auto-init` | `-a` | Auto-initialize new players from tournaments |
| `--default-elo` | `-e` | Default ELO for new players (default: 2075) |
| `--aliases` | | Player name aliases file |
| `--deceased` | | Deceased players file |
| `--check-names` | | Detect potential name duplicates |
| `--quiet` | `-q` | Suppress progress output |

### Running Tests

```bash
python test_elod.py
```

---

## Results and Output

All output files are placed in the `output/` directory.

### Per-Tournament CSV Files

For each tournament processed, a CSV file is generated with the tournament's name (e.g., `Europeo_2025.csv`). Columns:

| Column | Description |
|--------|-------------|
| `Posicion` | Final ranking position |
| `Jugador` | Player name (canonical, with aliases applied) |
| `ELOD Inicial` | ELO rating before this tournament |
| `Delta ELOD` | Rating change (+ or -) |
| `ELOD Final` | Rating after this tournament |
| `N. Oponentes` | Number of opponents faced |
| `N. Partidas` | Total games played (cumulative) |
| `Ultimo Torneo` | Display name of the tournament |

### Final Rankings CSV

The file `elod_final.csv` (produced by the last tournament processed) contains the overall standings after all tournaments. Same column format as above. Deceased players are excluded from this file.

### Progressive Excel Workbook

The file `elod_progresivos.xlsx` is a consolidated Excel workbook that tracks every player's ELO progression across all tournaments:

- **Title header** with FILE institution name and dynamic generation date (in Spanish)
- Column order: Deltas acumulados, Pos., JUGADOR, País, ELOD Actual, Último Torneo, N.Oponentes, N.Partidas, followed by per-tournament delta columns
- **Vertical tournament headers** for compact display of many tournament columns
- Participant count row below the headers
- Color-coded delta cells (green for positive, red for negative)
- Frozen panes (first 3 columns + first 5 rows) for easy navigation

### Output File List (Example)

```
output/
├── Europeo_2025.csv
├── Duplicada Mundial 1 - 2025.accdb.csv
├── Duplicada Mundial 2 - 2025.accdb.csv
├── Duplicada Mundial 3 - 2025.accdb.csv
├── PartidaBaAs1.csv
├── ...                          (one CSV per tournament)
├── elod_final.csv               (overall final rankings)
└── elod_progresivos.xlsx        (consolidated Excel workbook)
```

---

## Project Structure

```
elod/
├── elod.py                  # Main orchestrator class
├── elo_math.py              # ELO calculation formulas
├── player.py                # Player data model
├── tournament.py            # Tournament .txt file parser
├── mdb_reader.py            # Microsoft Access database reader
├── html_reader.py           # DupMaster HTML classification reader
├── image_reader.py          # OCR image processing (optional)
├── xlsx_reader.py           # Multi-category classification spreadsheet reader (.xlsx)
├── generate_progressive.py  # Generates the Excel workbook
├── ranking.py               # Ranking folders, ranking.cfg and rosters
├── pdf_report.py            # PDF table of current ratings
├── regenerate_all.py        # Combines manifests and regenerates all output
├── check_new_tournament.py  # Pre-flight QC for newly added tournaments
├── test_elod.py             # Test suite
├── __init__.py              # Package exports
├── requirements.txt         # Python dependencies
├── elod.spec                # PyInstaller build spec for Windows .exe
│
├── .github/workflows/
│   └── build.yml            # CI/CD: builds elod.exe on git tag push
│
├── scripts/
│   └── run_elod.bat         # Windows double-click launcher
│
├── data/                    # Tournament data, one folder per ranking
│   ├── internacional/       # International FILE ranking
│   │   ├── ranking.cfg
│   │   ├── 2022/ ... 2026/  # Year folders with tournament files and manifests
│   │   ├── torneos_all.manifiesto     # Combined manifest (auto-generated)
│   │   ├── jugadores_all.alias        # Player name aliases
│   │   ├── jugadores_fallecidos.txt   # Deceased players list
│   │   ├── nombres_display.txt        # Custom display names
│   │   └── jugadores_pais.txt         # Player countries
│   ├── usa/                 # United States ranking
│   │   ├── ranking.cfg
│   │   ├── jugadores_usa.xlsx         # Roster (universe of US players)
│   │   └── 2023/ ... 2026/  # Original images + US-only .txt results
│   └── GRIS NARANJA SIN FONDO.png     # FILE logo for Excel/PDF header
│
├── output/                  # Generated results, one folder per ranking
│   ├── internacional/elod_progresivos.xlsx
│   └── usa/elod_progresivos.xlsx, elod_ranking.pdf
│
└── resources/               # Test resources
    └── FILE/
        ├── game_test.txt
        └── inicio.elod
```

---

## ELO Calculation

### Formula

1. **Expected Win Probability:**
   ```
   E = (1 + erf(rating_diff / 400)) / 2
   ```

2. **K-Factor (experience-based):**
   - New players (< 50 games): K = 25
   - Experienced players (>= 50 games): K = 10

3. **Rating Change:**
   ```
   Delta ELO = K x (actual_result - expected_probability)
   ```

### Tournament Processing

In a tournament with N players, each player is compared pairwise against every other player. A higher-ranked player "wins" each pairwise comparison. Total games per player = N - 1.

**Example:** In a 5-player tournament, the 1st-place player wins 4 pairwise matches (against positions 2-5), while the 5th-place player loses 4.

### Configuration Constants

| Constant | Value | Description |
|----------|-------|-------------|
| `K_NEW_PLAYER` | 25 | K-factor for players with < 50 games |
| `K_EXPERIENCED` | 10 | K-factor for players with >= 50 games |
| `GAMES_THRESHOLD` | 50 | Games needed to become "experienced" |
| `RATING_FACTOR` | 400 | Standard ELO rating difference factor |
| `DEFAULT_ELO` | 2075 | Default rating for new players |

---

## License

MIT License

Copyright (c) 2026 FILE (Federacion Internacional de Lexico en Espanol)

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.

---

## Contributors

- Hector Klie
- Enric Hernandez
- Horacio Moavro
- Javier Lattuf
- Jose Luis Rodriguez
- Norma Garza
- Carlos Espinosa
- Luis Carestica
- Erol

---

## Version History

| Version | Date | Description |
|---------|------|-------------|
| 1.0 | February 2026 | Initial public release |
| 1.1 | March 2026 | Excel header with FILE title and dynamic date, reordered columns, vertical tournament headers, corrected tournament names (Cuba Scrabble, Panamá, Castellón) |
| 1.2 | November 2026 | `.xlsx` multi-category spreadsheet input (one manifest line per category game: `file.xlsx \| Etiqueta \| game`), progressive columns per category game, new-tournament QC tool; 2026 season: Austral Chile, Europeo Montpellier, Andino Cali, Norcenca Costa Rica, Mundial Playa del Carmen |
| 1.3 | December 2026 | Multiple independent rankings (one folder per ranking with `ranking.cfg` and optional roster), PDF table of current ratings, new United States Duplicate ranking (San Antonio 2023, Fort Lauderdale 2024, Nueva York 2025, Saint Petersburg 2026), international data moved to `data/internacional/` |
| 1.3.2 | December 2026 | Dropouts in multi-game tournaments are counted last instead of being left out; Copa FILE category fixed for a whole World Championship; mid-game dropouts outside World Championships ranked by points; `-` alias target to remove invalid entries |
