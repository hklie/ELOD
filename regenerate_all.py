#!/usr/bin/env python3
"""
Regenerate all ELOD files from year-specific manifests.

Each ranking lives in its own folder under data/ (see ranking.py), e.g.
data/internacional/ and data/usa/. For each ranking this script:
1. Reads its year manifests (data/<ranking>/YYYY/torneos_YYYY.manifiesto)
2. Generates the combined manifest (data/<ranking>/torneos_all.manifiesto)
3. Writes output/<ranking>/elod_progresivos.xlsx (and elod_ranking.pdf if
   the ranking's ranking.cfg sets pdf = si)

A data folder with no ranking sub-folders is processed as a single ranking
(old layout) and written directly to the output folder.
"""

import re
import sys
from pathlib import Path
from typing import List, Tuple

from generate_progressive import ProgressiveElod
from ranking import RankingConfig, discover_rankings


def find_year_manifests(data_path: Path) -> List[Tuple[int, Path]]:
    """Find all year-specific manifest files, sorted by year."""
    manifests = []
    for year_dir in data_path.iterdir():
        if year_dir.is_dir() and year_dir.name.isdigit():
            year = int(year_dir.name)
            manifest_path = year_dir / f"torneos_{year}.manifiesto"
            if manifest_path.exists():
                manifests.append((year, manifest_path))
    return sorted(manifests, key=lambda x: x[0])


def parse_year_manifest(year: int, manifest_path: Path) -> List[str]:
    """
    Parse a year manifest and return lines with year prefix added to file paths.
    """
    lines = []
    current_date_line = None
    last_was_blank = False

    with open(manifest_path, 'r', encoding='utf-8') as f:
        for line in f:
            stripped = line.rstrip('\n').strip()

            # Skip comments
            if stripped.startswith('#'):
                continue

            # Handle empty lines - only add one blank line between tournaments
            if not stripped:
                if lines and not last_was_blank:
                    lines.append('')
                    last_was_blank = True
                continue

            last_was_blank = False

            # Check if this is a date line (DD-MM-YYYY)
            if re.match(r'^\d{1,2}-\d{2}-\d{4}', stripped):
                current_date_line = stripped
                lines.append(stripped)
            else:
                # This is a file path - prepend year folder
                lines.append(f"{year}/{stripped}")

    # Remove trailing blank lines
    while lines and lines[-1] == '':
        lines.pop()

    return lines


def generate_combined_manifest(data_path: Path, output_path: Path) -> int:
    """
    Generate the combined manifest from all year manifests.
    Returns the number of tournament files found.
    """
    year_manifests = find_year_manifests(data_path)

    if not year_manifests:
        print("Error: No year manifests found")
        return 0

    all_lines = [
        "# Todos los Torneos - Generado automáticamente desde manifiestos por año",
        "# Formato: Fechas se especifican como DD-MM-YYYY seguido por el nombre del evento despues del caracter #",
        ""
    ]

    file_count = 0

    for year, manifest_path in year_manifests:
        all_lines.append(f"# === {year} ===")
        year_lines = parse_year_manifest(year, manifest_path)

        for line in year_lines:
            all_lines.append(line)
            # Count tournament files (non-empty, non-date, non-comment lines)
            if line and not line.startswith('#') and not re.match(r'^\d{1,2}-\d{2}-\d{4}', line):
                file_count += 1

        all_lines.append("")  # Blank line between years

    # Write combined manifest
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write('\n'.join(all_lines))

    print(f"Generated {output_path}")
    print(f"  Years: {[y for y, _ in year_manifests]}")
    print(f"  Tournament files: {file_count}")

    return file_count


def run_elod_processing(cfg: RankingConfig, output_path: Path, show: bool = False):
    """Process one ranking: Excel workbook (+ PDF if configured)."""
    roster = cfg.load_roster()

    print(f"\nGenerating elod_progresivos.xlsx for '{cfg.nombre}'...", flush=True)
    prog = ProgressiveElod()
    prog.process_tournaments(
        manifest_path=str(cfg.manifest),
        alias_path=str(cfg.aliases) if cfg.aliases else None,
        base_path=str(cfg.path),
        deceased_path=str(cfg.deceased) if cfg.deceased else None,
        display_names_path=str(cfg.display_names) if cfg.display_names else None,
        country_path=str(cfg.countries) if cfg.countries else None,
        roster=roster,
    )
    output_path.mkdir(parents=True, exist_ok=True)
    prog.generate_excel(str(output_path / "elod_progresivos.xlsx"), subtitle=cfg.titulo)

    if cfg.pdf:
        from pdf_report import generate_pdf
        pdf = generate_pdf(prog, str(output_path / "elod_ranking.pdf"), cfg.titulo)
        print(f"PDF saved to: {pdf}")

    for tournament, names in prog.dropped_players.items():
        print(f"  [roster] {tournament}: ignored {len(names)} non-roster player(s): "
              f"{', '.join(sorted(names))}")

    if show:
        print_ranking(prog, cfg)
    return prog


def print_ranking(prog, cfg: RankingConfig):
    """Print the final ranking table to the console."""
    from generate_progressive import name_to_lastname_firstname
    rows = prog.ranked_players()
    print(f"\n=== {cfg.titulo} ({len(rows)} jugadores) ===")
    print(f"{'Pos':>4}  {'Jugador':30} {prog.country_header:26} {'ELOD':>5} "
          f"{'Torn.':>5}  Último torneo")
    print("-" * 105)
    for pos, (name, p) in enumerate(rows, 1):
        print(f"{pos:>4}  {name_to_lastname_firstname(name, prog.display_names)[:30]:30} "
              f"{prog.country_data.get(name, '')[:26]:26} {round(p.elo):>5} "
              f"{p.tourneys:>5}  {p.last_tourney}")


def main():
    import argparse

    parser = argparse.ArgumentParser(
        description='Regenerate all ELOD rankings from year-specific manifests'
    )
    parser.add_argument('--data-path', '-d', default='data',
                        help='Path to data directory (default: data)')
    parser.add_argument('--output-path', '-o', default='output',
                        help='Path to output directory (default: output)')
    parser.add_argument('--ranking', '-r', action='append',
                        help='Only process this ranking folder (e.g. usa); repeatable')
    parser.add_argument('--manifest-only', action='store_true',
                        help='Only regenerate the combined manifests, skip ELOD processing')
    parser.add_argument('--mostrar', '--show', action='store_true',
                        help='Print the final ranking table(s) to the console')

    args = parser.parse_args()

    data_path = Path(args.data_path)
    output_path = Path(args.output_path)

    if not data_path.exists():
        print(f"Error: Data path not found: {data_path}")
        sys.exit(1)

    rankings = discover_rankings(data_path)
    if args.ranking:
        wanted = {r.lower() for r in args.ranking}
        rankings = [r for r in rankings if r.key.lower() in wanted]
        if not rankings:
            print(f"Error: ranking(s) not found: {', '.join(args.ranking)}")
            sys.exit(1)

    for cfg in rankings:
        legacy = cfg.path.resolve() == data_path.resolve()
        out = output_path if legacy else output_path / cfg.key

        print(f"=== [{cfg.nombre}] Generating combined manifest ===")
        if generate_combined_manifest(cfg.path, cfg.manifest) == 0:
            sys.exit(1)
        if args.manifest_only:
            continue

        print(f"\n=== [{cfg.nombre}] Processing ELOD ===")
        run_elod_processing(cfg, out, show=args.mostrar)
        print(f"Output files in: {out}/\n")

    print("=== Complete ===")


if __name__ == '__main__':
    main()
