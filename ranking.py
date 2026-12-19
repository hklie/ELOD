#!/usr/bin/env python3
"""
Ranking definitions: one folder per ranking under data/.

    data/
      internacional/          <- ranking folder
        ranking.cfg           <- title, roster, options
        2022/ ... 2026/       <- year folders, each with torneos_YYYY.manifiesto
        jugadores_all.alias   <- optional per-ranking support files
        jugadores_pais.txt
        jugadores_fallecidos.txt
        nombres_display.txt
      usa/
        ranking.cfg
        jugadores_usa.xlsx    <- roster: the universe of players of this ranking
        2023/ ... 2026/

ranking.cfg is a simple "key = value" file:

    nombre    = Estados Unidos                          # short name
    titulo    = Elo Duplicada - Ranking Estados Unidos  # Excel/PDF subtitle
    roster    = jugadores_usa.xlsx                      # optional player universe
    columna_ubicacion = Club                            # roster column shown as location
    columna_pais      = Pais Origen                     # roster column with country
    pdf       = si                                      # also produce a PDF table

When a roster is given, only roster players are rated: any other name found in a
tournament file is dropped (with a warning). Tournament names are matched to the
roster ignoring accents, case and spaces, after applying the ranking's aliases.

A data folder without ranking sub-folders (the old layout, e.g. examples/data)
is treated as a single ranking.
"""

import re
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional

CONFIG_FILE = "ranking.cfg"


def normalize_key(name: str) -> str:
    """Accent/case/space-insensitive key used to match names."""
    s = unicodedata.normalize('NFKD', str(name))
    s = ''.join(c for c in s if not unicodedata.combining(c))
    return re.sub(r'[^a-z0-9]', '', s.lower())


def roster_display_name(full_name: str) -> str:
    """'Luis Enrique Oliveros' -> 'OLIVEROS, Luis Enrique'; 'July de Marcano' -> 'DE MARCANO, July'."""
    words = full_name.split()
    if len(words) < 2:
        return full_name
    particles = {'de', 'del', 'la', 'las', 'los', 'da', 'do', 'van', 'von', 'y'}
    i = len(words) - 1
    while i > 1 and words[i - 1].lower() in particles:
        i -= 1
    surname = ' '.join(words[i:]).upper()
    first = ' '.join(words[:i])
    return f"{surname}, {first}"


@dataclass
class RosterEntry:
    name: str                       # canonical (no spaces), e.g. "HectorKlie"
    full_name: str                  # as written in the roster
    location: str = ""
    country: str = ""


class Roster:
    """Universe of players for a ranking, read from .xlsx or .csv."""

    def __init__(self, path: Path, location_column: str = "", country_column: str = ""):
        self.path = Path(path)
        self.entries: Dict[str, RosterEntry] = {}
        self._by_key: Dict[str, str] = {}
        rows = self._read_rows()
        for row in rows:
            full = str(row.get('Jugador') or '').strip()
            if not full:
                continue
            canonical = full.replace(' ', '')
            entry = RosterEntry(
                name=canonical,
                full_name=full,
                location=str(row.get(location_column) or '').strip() if location_column else '',
                country=str(row.get(country_column) or '').strip() if country_column else '',
            )
            self.entries[canonical] = entry
            self._by_key[normalize_key(full)] = canonical

    def _read_rows(self) -> List[Dict]:
        if self.path.suffix.lower() == '.csv':
            import csv
            with open(self.path, encoding='utf-8-sig', newline='') as f:
                return list(csv.DictReader(f))
        from openpyxl import load_workbook
        wb = load_workbook(self.path, read_only=True, data_only=True)
        try:
            for ws in wb.worksheets:
                rows = list(ws.iter_rows(values_only=True))
                if not rows:
                    continue
                header = [str(c).strip() if c is not None else '' for c in rows[0]]
                if 'Jugador' in header:
                    return [dict(zip(header, r)) for r in rows[1:]]
        finally:
            wb.close()
        raise ValueError(f"No sheet in {self.path.name} has a 'Jugador' column")

    def resolve(self, name: str) -> Optional[str]:
        """Canonical roster name for a tournament name, or None if not in the roster."""
        if name in self.entries:
            return name
        return self._by_key.get(normalize_key(name))

    def display_names(self) -> Dict[str, str]:
        return {n: roster_display_name(e.full_name) for n, e in self.entries.items()}

    def locations(self) -> Dict[str, str]:
        return {n: e.location for n, e in self.entries.items() if e.location}

    def countries(self) -> Dict[str, str]:
        return {n: e.country for n, e in self.entries.items() if e.country}


@dataclass
class RankingConfig:
    path: Path                              # ranking folder
    key: str                                # folder name, e.g. "usa"
    nombre: str = "Internacional"
    titulo: str = "Elo Duplicada - Ranking Internacional"
    roster_file: str = ""
    columna_ubicacion: str = ""
    columna_pais: str = ""
    pdf: bool = False
    extra: Dict[str, str] = field(default_factory=dict)

    # --- support files (optional, inside the ranking folder) ---
    @property
    def manifest(self) -> Path:
        return self.path / "torneos_all.manifiesto"

    def _opt(self, name: str) -> Optional[Path]:
        p = self.path / name
        return p if p.exists() else None

    @property
    def aliases(self) -> Optional[Path]:
        return self._opt("jugadores_all.alias")

    @property
    def deceased(self) -> Optional[Path]:
        return self._opt("jugadores_fallecidos.txt")

    @property
    def display_names(self) -> Optional[Path]:
        return self._opt("nombres_display.txt")

    @property
    def countries(self) -> Optional[Path]:
        return self._opt("jugadores_pais.txt")

    def load_roster(self) -> Optional[Roster]:
        if not self.roster_file:
            return None
        return Roster(self.path / self.roster_file, self.columna_ubicacion, self.columna_pais)

    @classmethod
    def load(cls, folder: Path) -> "RankingConfig":
        folder = Path(folder)
        cfg = cls(path=folder, key=folder.name)
        cfg_file = folder / CONFIG_FILE
        if not cfg_file.exists():
            return cfg
        for line in cfg_file.read_text(encoding='utf-8-sig').splitlines():
            line = line.split('#', 1)[0].strip()
            if '=' not in line:
                continue
            k, v = (s.strip() for s in line.split('=', 1))
            k = k.lower()
            if k == 'nombre':
                cfg.nombre = v
            elif k == 'titulo':
                cfg.titulo = v
            elif k == 'roster':
                cfg.roster_file = v
            elif k == 'columna_ubicacion':
                cfg.columna_ubicacion = v
            elif k == 'columna_pais':
                cfg.columna_pais = v
            elif k == 'pdf':
                cfg.pdf = v.lower() in {'si', 'sí', 'yes', 'true', '1'}
            else:
                cfg.extra[k] = v
        return cfg


def discover_rankings(data_path: Path) -> List[RankingConfig]:
    """Ranking folders under data_path (those with a ranking.cfg), sorted by name.

    Falls back to treating data_path itself as one ranking (legacy layout).
    """
    data_path = Path(data_path)
    found = [RankingConfig.load(d) for d in sorted(data_path.iterdir())
             if d.is_dir() and (d / CONFIG_FILE).exists()]
    if found:
        return found
    return [RankingConfig.load(data_path)]
