#!/usr/bin/env python3
"""
PDF table of current ELOD ratings for a ranking (one row per player).

Columns: Pos. | Jugador | Ubicación (or País) | ELOD | Torneos | Último torneo
"""

from datetime import datetime
from pathlib import Path

MESES = {1: "enero", 2: "febrero", 3: "marzo", 4: "abril", 5: "mayo", 6: "junio",
         7: "julio", 8: "agosto", 9: "septiembre", 10: "octubre", 11: "noviembre",
         12: "diciembre"}


def generate_pdf(prog, output_path: str, subtitle: str) -> str:
    """Write the current ranking held by a processed ProgressiveElod to a PDF."""
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import cm
    from reportlab.platypus import (SimpleDocTemplate, Table, TableStyle,
                                    Paragraph, Spacer, Image)

    try:
        from generate_progressive import name_to_lastname_firstname
    except ImportError:
        from .generate_progressive import name_to_lastname_firstname

    now = datetime.now()
    fecha = f"{now.day} de {MESES[now.month]} de {now.year}"

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle('t', parent=styles['Title'], fontSize=15, spaceAfter=2)
    sub_style = ParagraphStyle('s', parent=styles['Heading2'], fontSize=12,
                               alignment=1, spaceAfter=2)
    date_style = ParagraphStyle('d', parent=styles['Normal'], alignment=1,
                                textColor=colors.HexColor('#555555'))
    cell_style = ParagraphStyle('c', parent=styles['Normal'], fontSize=9, leading=11)

    story = []
    logo = Path(__file__).parent / "data" / "GRIS NARANJA SIN FONDO.png"
    if logo.exists():
        try:  # PNG logos need Pillow, which the Windows build may not bundle
            from reportlab.lib.utils import ImageReader
            ImageReader(str(logo)).getSize()
            story.append(Image(str(logo), width=3.0 * cm, height=2.0 * cm))
        except Exception:
            pass
    story += [
        Paragraph("Federación Internacional de Léxico en Español (FILE)", title_style),
        Paragraph(subtitle, sub_style),
        Paragraph(f"Actualizado al {fecha}", date_style),
        Spacer(1, 0.4 * cm),
    ]

    header = ["Pos.", "Jugador", prog.country_header, "ELOD", "Torneos", "Último torneo"]
    data = [header]
    for pos, (name, player) in enumerate(prog.ranked_players(), 1):
        data.append([
            f"{pos}",
            Paragraph(name_to_lastname_firstname(name, prog.display_names), cell_style),
            Paragraph(prog.country_data.get(name, ""), cell_style),
            f"{round(player.elo)}",
            f"{player.tourneys}",
            Paragraph(player.last_tourney, cell_style),
        ])

    widths = [1.2 * cm, 4.6 * cm, 4.2 * cm, 1.6 * cm, 1.6 * cm, 5.0 * cm]
    table = Table(data, colWidths=widths, repeatRows=1)
    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#CCCCCC')),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 9),
        ('ALIGN', (0, 0), (0, -1), 'CENTER'),
        ('ALIGN', (3, 0), (4, -1), 'CENTER'),
        ('FONTNAME', (3, 1), (3, -1), 'Helvetica-Bold'),
        ('BACKGROUND', (3, 1), (3, -1), colors.HexColor('#FFF59D')),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('GRID', (0, 0), (-1, -1), 0.4, colors.HexColor('#999999')),
        ('ROWBACKGROUNDS', (0, 1), (2, -1), [colors.white, colors.HexColor('#F4F4F4')]),
        ('ROWBACKGROUNDS', (4, 1), (-1, -1), [colors.white, colors.HexColor('#F4F4F4')]),
    ]))
    story.append(table)

    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    doc = SimpleDocTemplate(str(output_path), pagesize=A4,
                            leftMargin=1.5 * cm, rightMargin=1.5 * cm,
                            topMargin=1.2 * cm, bottomMargin=1.2 * cm,
                            title=subtitle, author="FILE")
    doc.build(story)
    return str(output_path)
