"""
General-purpose document PDF generator.

Produces professional reports, summaries, and plans with a cover-style
header, accent-bar section headings, body text, optional tables, and
bullet lists.

Quick start
-----------
    from tools.pdf_generator.document_template import generate

    data = {
        "title": "Q1 Performance Report",
        "subtitle": "Engineering Division",
        "date": "2026-04-04",
        "author": "Ayush Puri",
        "sections": [
            {
                "heading": "Executive Summary",
                "content": "This quarter we shipped..."
            },
            {
                "heading": "Key Metrics",
                "content": "Details below.",
                "table": {
                    "headers": ["Metric", "Q4", "Q1", "Delta"],
                    "rows": [
                        ["Uptime", "99.2%", "99.8%", "+0.6%"],
                        ["Deploy freq", "12/wk", "18/wk", "+50%"]
                    ]
                }
            },
            {
                "heading": "Action Items",
                "bullets": [
                    "Migrate auth service to new cluster",
                    "Hire two senior backend engineers",
                    "Complete SOC-2 audit by June"
                ]
            }
        ],
        "footer_text": "Confidential"
    }
    generate(data, "report.pdf")
"""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path
from typing import Any

from reportlab.lib.pagesizes import LETTER
from reportlab.lib.units import inch
from reportlab.platypus import (
    BaseDocTemplate,
    Frame,
    NextPageTemplate,
    PageTemplate,
    Paragraph,
    Spacer,
    Table,
)

from tools.pdf_generator.styles import COLORS, FONTS, SPACING, STYLES, base_table_style


# ---------------------------------------------------------------------------
# Page drawing callbacks
# ---------------------------------------------------------------------------

def _draw_cover_header(canvas, doc, title: str, subtitle: str, date_str: str, author: str):
    w, h = doc.pagesize
    hh = SPACING.HEADER_HEIGHT + 10

    # Notebook yellow page background
    canvas.saveState()
    canvas.setFillColor(COLORS.LIGHT_BG)
    canvas.rect(0, 0, w, h, fill=True, stroke=False)

    # Header band
    canvas.setFillColor(COLORS.PRIMARY)
    canvas.rect(0, h - hh, w, hh, fill=True, stroke=False)

    # Accent stripe
    canvas.setFillColor(COLORS.SECONDARY)
    canvas.rect(0, h - hh, w, 3, fill=True, stroke=False)

    # Title
    canvas.setFillColor(COLORS.WHITE)
    canvas.setFont(FONTS.FAMILY_BOLD, FONTS.SIZE_TITLE)
    canvas.drawString(SPACING.PAGE_MARGIN, h - 44, title)

    # Subtitle + author
    y = h - 66
    if subtitle:
        canvas.setFillColor(COLORS.MID_GRAY)
        canvas.setFont(FONTS.FAMILY, FONTS.SIZE_SUBTITLE)
        canvas.drawString(SPACING.PAGE_MARGIN, y, subtitle)
        y -= 18

    meta_parts = []
    if author:
        meta_parts.append(author)
    meta_parts.append(date_str)
    meta_line = "  |  ".join(meta_parts)
    canvas.setFillColor(COLORS.MID_GRAY)
    canvas.setFont(FONTS.FAMILY, FONTS.SIZE_SMALL)
    canvas.drawString(SPACING.PAGE_MARGIN, y, meta_line)

    canvas.restoreState()


def _draw_footer(canvas, doc, footer_text: str = ""):
    w, _ = doc.pagesize
    canvas.saveState()
    # Rule
    canvas.setStrokeColor(COLORS.MID_GRAY)
    canvas.setLineWidth(0.4)
    canvas.line(SPACING.PAGE_MARGIN, 34, w - SPACING.PAGE_MARGIN, 34)
    # Page number
    canvas.setFillColor(COLORS.MID_GRAY)
    canvas.setFont(FONTS.FAMILY, FONTS.SIZE_TINY)
    canvas.drawCentredString(w / 2, 22, f"Page {doc.page}")
    # Optional left footer text
    if footer_text:
        canvas.drawString(SPACING.PAGE_MARGIN, 22, footer_text)
    canvas.restoreState()


# ---------------------------------------------------------------------------
# Section builders
# ---------------------------------------------------------------------------

def _build_section(section: dict) -> list:
    """Convert one section dict into a list of flowables."""
    elements: list = []

    heading = section.get("heading", "")
    content = section.get("content", "")
    bullets = section.get("bullets", [])
    table_data = section.get("table")

    # Heading with accent bar — use a tiny colored table as the bar
    if heading:
        # Accent bar + heading in one line
        bar_table = Table(
            [[""]], colWidths=[4], rowHeights=[FONTS.SIZE_HEADING * 1.3],
        )
        bar_table.setStyle([
            ("BACKGROUND", (0, 0), (0, 0), COLORS.SECONDARY),
            ("LEFTPADDING", (0, 0), (0, 0), 0),
            ("RIGHTPADDING", (0, 0), (0, 0), 0),
            ("TOPPADDING", (0, 0), (0, 0), 0),
            ("BOTTOMPADDING", (0, 0), (0, 0), 0),
        ])

        heading_para = Paragraph(heading, STYLES.HEADING)
        # Wrap bar + heading in a two-column table
        row = [[bar_table, heading_para]]
        ht = Table(row, colWidths=[10, None], hAlign="LEFT")
        ht.setStyle([
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("LEFTPADDING", (0, 0), (-1, -1), 0),
            ("RIGHTPADDING", (0, 0), (-1, -1), 0),
            ("TOPPADDING", (0, 0), (-1, -1), 0),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
        ])
        elements.append(Spacer(1, SPACING.SECTION_GAP))
        elements.append(ht)

    # Body content
    if content:
        # Support multi-paragraph via double newline
        for para_text in content.split("\n\n"):
            para_text = para_text.strip()
            if para_text:
                elements.append(Paragraph(para_text.replace("\n", "<br/>"), STYLES.BODY))
                elements.append(Spacer(1, 4))

    # Bullet list
    for item in bullets:
        elements.append(Paragraph(f"\u2022  {item}", STYLES.BULLET))

    # Table
    if table_data:
        headers = table_data.get("headers", [])
        rows = table_data.get("rows", [])
        all_rows = [headers] + rows if headers else rows
        ncols = len(all_rows[0]) if all_rows else 0
        available = LETTER[0] - 2 * SPACING.PAGE_MARGIN
        col_w = available / ncols if ncols else available

        t = Table(all_rows, colWidths=[col_w] * ncols, hAlign="LEFT")
        t.setStyle(base_table_style())
        # Left-align first column body cells
        t.setStyle([("ALIGN", (0, 1), (0, -1), "LEFT")])
        elements.append(Spacer(1, 8))
        elements.append(t)

    return elements


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def generate(data: dict[str, Any] | str, output_path: str = "document.pdf") -> str:
    """Generate a general-purpose document PDF.

    Parameters
    ----------
    data : dict or JSON string
    output_path : str

    Returns
    -------
    str  — absolute path of the generated PDF.
    """
    if isinstance(data, str):
        data = json.loads(data)

    title = data.get("title", "Document")
    subtitle = data.get("subtitle", "")
    date_str = data.get("date", str(date.today()))
    author = data.get("author", "")
    sections = data.get("sections", [])
    footer_text = data.get("footer_text", "")

    w, h = LETTER
    margin = SPACING.PAGE_MARGIN
    header_h = SPACING.HEADER_HEIGHT + 10

    frame_first = Frame(
        margin, SPACING.FOOTER_HEIGHT + 10,
        w - 2 * margin,
        h - header_h - SPACING.FOOTER_HEIGHT - 20,
        id="first",
    )
    frame_later = Frame(
        margin, SPACING.FOOTER_HEIGHT + 10,
        w - 2 * margin,
        h - margin - SPACING.FOOTER_HEIGHT - 10,
        id="later",
    )

    def on_first(canvas, doc):
        _draw_cover_header(canvas, doc, title, subtitle, date_str, author)
        _draw_footer(canvas, doc, footer_text)

    def on_later(canvas, doc):
        w, h = doc.pagesize
        canvas.saveState()
        canvas.setFillColor(COLORS.LIGHT_BG)
        canvas.rect(0, 0, w, h, fill=True, stroke=False)
        canvas.restoreState()
        _draw_footer(canvas, doc, footer_text)

    doc = BaseDocTemplate(
        output_path, pagesize=LETTER,
        leftMargin=margin, rightMargin=margin,
        topMargin=margin, bottomMargin=margin,
    )
    doc.addPageTemplates([
        PageTemplate(id="First", frames=[frame_first], onPage=on_first),
        PageTemplate(id="Later", frames=[frame_later], onPage=on_later),
    ])

    story: list = [NextPageTemplate("Later")]
    for section in sections:
        story.extend(_build_section(section))

    doc.build(story)
    return str(Path(output_path).resolve())
