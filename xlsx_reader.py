#!/usr/bin/env python3
"""
Reader for multi-category classification spreadsheets (.xlsx).

Used for World Championship results exported as a single sheet where each row
is a player and each game ("partida") has its own block of columns:

    Categoria | Etiqueta | Puesto | Jugador | Afiliacion |
    P1_Puntos | P1_Bonos | P1_Total | P1_Master | P1_Pct |
    P2_... | P3_... | Puntos | Bonos | Total | ... | Partidas

`Etiqueta` names the competition (e.g. "Copa Mundial", "Copa FILE", "Sub-21").
Each competition is rated as its own pool of players. Not every competition
plays every P-column: e.g. Copa FILE and Sub-21 only play P2 and P3, which are
their games 1 and 2.

A single game is selected in the manifest with the syntax:

    Duplicada_Mundial_2026_Clasificacion.xlsx | Copa Mundial | 1

where the last field is the game number *within that Etiqueta* (1 = the first
P-column that has results for that Etiqueta). An explicit column such as `P2`
is also accepted.

Players are ranked by P*_Pct (falling back to P*_Total), descending. Ties are
broken by the overall `Puesto` in the sheet.
"""

import re
import unicodedata
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Tuple

SELECTOR_SEP = '|'


class XlsxReaderError(Exception):
    """Raised when the spreadsheet cannot be read or the selector is invalid."""


@dataclass
class XlsxRanking:
    position: int
    name: str
    total: Optional[float]
    pct: Optional[float]


def split_selector(spec: str) -> Tuple[str, Optional[str], Optional[str]]:
    """
    Split a manifest entry 'path | Etiqueta | game' into its parts.

    Returns (path, etiqueta, game); etiqueta/game are None if not present.
    """
    parts = [p.strip() for p in spec.split(SELECTOR_SEP)]
    if len(parts) == 1:
        return parts[0], None, None
    if len(parts) != 3 or not all(parts):
        raise XlsxReaderError(
            f"Invalid spreadsheet selector '{spec}'. "
            f"Expected: 'file.xlsx | Etiqueta | game_number'"
        )
    return parts[0], parts[1], parts[2]


def _norm(s: str) -> str:
    s = unicodedata.normalize('NFKD', str(s))
    s = ''.join(c for c in s if not unicodedata.combining(c))
    return re.sub(r'\s+', ' ', s).strip().lower()


class XlsxReader:
    """Reads per-game rankings from a classification spreadsheet."""

    REQUIRED = ('Etiqueta', 'Jugador')

    def __init__(self, file_path: str):
        self.file_path = Path(file_path)
        if not self.file_path.exists():
            raise XlsxReaderError(f"Spreadsheet not found: {self.file_path}")
        self.header, self.rows = self._read()

    def _read(self):
        try:
            from openpyxl import load_workbook
        except ImportError as e:
            raise XlsxReaderError("openpyxl is required to read .xlsx files") from e

        wb = load_workbook(self.file_path, read_only=True, data_only=True)
        try:
            # Use the first sheet that has the required headers
            for ws in wb.worksheets:
                rows = list(ws.iter_rows(values_only=True))
                if not rows:
                    continue
                header = [str(c).strip() if c is not None else '' for c in rows[0]]
                if all(h in header for h in self.REQUIRED):
                    data = [dict(zip(header, r)) for r in rows[1:]
                            if r and any(v is not None for v in r)]
                    return header, data
        finally:
            wb.close()
        raise XlsxReaderError(
            f"No sheet in {self.file_path.name} has the columns {self.REQUIRED}"
        )

    # ------------------------------------------------------------------ helpers
    def game_columns(self) -> List[str]:
        """P-column prefixes present in the sheet, in order (e.g. ['P1','P2','P3'])."""
        prefixes = []
        for h in self.header:
            m = re.match(r'^(P\d+)_', h)
            if m and m.group(1) not in prefixes:
                prefixes.append(m.group(1))
        return sorted(prefixes, key=lambda p: int(p[1:]))

    def etiquetas(self) -> List[str]:
        seen = []
        for r in self.rows:
            e = r.get('Etiqueta')
            if e is not None and str(e).strip() not in seen:
                seen.append(str(e).strip())
        return seen

    def _rows_for(self, etiqueta: str) -> List[Dict]:
        target = _norm(etiqueta)
        rows = [r for r in self.rows
                if r.get('Etiqueta') is not None and _norm(r['Etiqueta']) == target]
        if not rows:
            raise XlsxReaderError(
                f"Etiqueta '{etiqueta}' not found in {self.file_path.name}. "
                f"Available: {self.etiquetas()}"
            )
        return rows

    @staticmethod
    def _score(row: Dict, prefix: str) -> Tuple[Optional[float], Optional[float]]:
        def num(v):
            if v is None or (isinstance(v, str) and not v.strip()):
                return None
            try:
                return float(v)
            except (TypeError, ValueError):
                return None
        return num(row.get(f'{prefix}_Total')), num(row.get(f'{prefix}_Pct'))

    def games_for(self, etiqueta: str) -> List[str]:
        """P-columns in which at least one player of this Etiqueta has a result."""
        rows = self._rows_for(etiqueta)
        return [p for p in self.game_columns()
                if any(any(v is not None for v in self._score(r, p)) for r in rows)]

    def resolve_game(self, etiqueta: str, game: str) -> str:
        """Map a game number (1-based within the Etiqueta) or 'Pn' to a column prefix."""
        game = str(game).strip()
        if re.fullmatch(r'[Pp]\d+', game):
            prefix = game.upper()
            if prefix not in self.game_columns():
                raise XlsxReaderError(f"Column {prefix} not in {self.file_path.name}")
            return prefix
        if not game.isdigit():
            raise XlsxReaderError(f"Invalid game '{game}': use a number (1, 2...) or Pn")
        games = self.games_for(etiqueta)
        idx = int(game)
        if not 1 <= idx <= len(games):
            raise XlsxReaderError(
                f"'{etiqueta}' has {len(games)} game(s) ({', '.join(games)}); "
                f"game {idx} does not exist"
            )
        return games[idx - 1]

    # ------------------------------------------------------------------ public
    def get_rankings(self, etiqueta: str, game: str) -> List[XlsxRanking]:
        """Ranking for one game of one Etiqueta (players without a result are skipped)."""
        prefix = self.resolve_game(etiqueta, game)
        scored = []
        for order, r in enumerate(self._rows_for(etiqueta)):
            total, pct = self._score(r, prefix)
            if total is None and pct is None:
                continue
            if (total or 0) == 0 and (pct or 0) == 0:
                continue  # 0 points: did not show up, not rated
            name = str(r.get('Jugador') or '').strip()
            if not name:
                continue
            puesto = r.get('Puesto')
            try:
                puesto = float(puesto)
            except (TypeError, ValueError):
                puesto = float(order)
            key = pct if pct is not None else total
            scored.append((-key, puesto, order, name, total, pct))
        scored.sort()
        return [XlsxRanking(i, s[3], s[4], s[5]) for i, s in enumerate(scored, 1)]

    def get_absent(self, etiqueta: str, game: str) -> List[str]:
        """Players of this Etiqueta with no result (empty or 0) in the selected game."""
        prefix = self.resolve_game(etiqueta, game)
        absent = []
        for r in self._rows_for(etiqueta):
            total, pct = self._score(r, prefix)
            name = str(r.get('Jugador') or '').strip()
            if name and not (total or pct):
                absent.append(name)
        return absent

    def label(self, etiqueta: str, game: str) -> str:
        """Human label for a selected game, e.g. 'Copa Mundial P1'."""
        canonical = self._rows_for(etiqueta)[0]['Etiqueta']
        prefix = self.resolve_game(etiqueta, game)
        number = self.games_for(etiqueta).index(prefix) + 1
        return f"{str(canonical).strip()} P{number}"


def main():
    import argparse
    ap = argparse.ArgumentParser(description="Show rankings from a classification .xlsx")
    ap.add_argument('file')
    ap.add_argument('etiqueta', nargs='?')
    ap.add_argument('game', nargs='?')
    args = ap.parse_args()

    reader = XlsxReader(args.file)
    if not args.etiqueta:
        for e in reader.etiquetas():
            print(f"{e}: games {', '.join(reader.games_for(e))}")
        return
    games = [args.game] if args.game else [str(i) for i in
                                           range(1, len(reader.games_for(args.etiqueta)) + 1)]
    for g in games:
        print(f"== {reader.label(args.etiqueta, g)} ({reader.resolve_game(args.etiqueta, g)}) ==")
        for r in reader.get_rankings(args.etiqueta, g):
            print(f"{r.position:3}. {r.name:40} total={r.total}  pct={r.pct}")


if __name__ == '__main__':
    main()
