"""
Data-focused table PDF generator.

Produces clean, styled tables with alternating row colors, styled headers,
title/description, and auto-calculated column widths.

Quick start
-----------
    from tools.pdf_generator.table_template import generate

    data = {
        "title": "Employee Directory",
        "description": "Full-time staff as of Q1 2026.",
        "date": "2026-04-04",
        "headers": ["Name", "Department", "Role", "Start Date", "Location"],
        "rows": [
            ["Alice Chen", "Engineering", "Staff Engineer", "2021-03-15", "SF"],
            ["Bob Patel", "Design", "Senior Designer", "2022-01-10", "NYC"],
            ["Carol Wu", "Product", "PM Lead", "2020-08-22", "Remote"],
        ],
        "column_alignments": ["LEFT", "LEFT", "LEFT", "CENTER", "CENTER"],
        "footer_text": "Internal use only"
    }
    generate(data, "directory.pdf")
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
    TableStyle,
)

from tools.pdf_generator.styles import COLORS, FONTS, SPACING, STYLES, base_table_style


# ---------------------------------------------------------------------------
# Page drawing callbacks
# ---------------------------------------------------------------------------

def _draw_header(canvas, doc, title: str, description: str, date_str: str):
    """Draw the dark header band on the first page."""
    w, h = doc.pagesize
    hh = SPACING.HEADER_HEIGHT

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
    canvas.drawString(SPACING.PAGE_MARGIN, h - 42, title)

    # Description
    if description:
        canvas.setFillColor(COLORS.MID_GRAY)
        canvas.setFont(FONTS.FAMILY, FONTS.SIZE_SUBTITLE)
        canvas.drawString(SPACING.PAGE_MARGIN, h - 62, description)

    # Date
    canvas.setFillColor(COLORS.MID_GRAY)
    canvas.setFont(FONTS.FAMILY, FONTS.SIZE_SMALL)
    canvas.drawRightString(w - SPACING.PAGE_MARGIN, h - 42, date_str)

    canvas.restoreState()


def _draw_footer(canvas, doc, footer_text: str = ""):
    """Page number footer on every page."""
    w, _ = doc.pagesize
    canvas.saveState()
    canvas.setStrokeColor(COLORS.MID_GRAY)
    canvas.setLineWidth(0.4)
    canvas.line(SPACING.PAGE_MARGIN, 34, w - SPACING.PAGE_MARGIN, 34)
    canvas.setFillColor(COLORS.MID_GRAY)
    canvas.setFont(FONTS.FAMILY, FONTS.SIZE_TINY)
    canvas.drawCentredString(w / 2, 22, f"Page {doc.page}")
    if footer_text:
        canvas.drawString(SPACING.PAGE_MARGIN, 22, footer_text)
    canvas.restoreState()


# ---------------------------------------------------------------------------
# Column width calculation
# ---------------------------------------------------------------------------

def _compute_col_widths(headers: list[str], rows: list[list[str]], available_width: float) -> list[float]:
    """Compute proportional column widths based on content length.

    Uses a weighted approach: header length counts double, then we look at
    the average content length per column. The result is proportional widths
    that sum to ``available_width``.
    """
    ncols = len(headers)
    if ncols == 0:
        return []

    # Gather max content length per column (header weight = 2x)
    weights = []
    for col_idx in range(ncols):
        max_len = len(str(headers[col_idx])) * 2  # header counts double
        for row in rows:
            if col_idx < len(row):
                cell_len = len(str(row[col_idx]))
                if cell_len > max_len:
                    max_len = cell_len
        weights.append(max(max_len, 4))  # minimum weight

    total_weight = sum(weights)
    # Ensure minimum 0.8 inch per column, scale down others if needed
    min_col = 0.8 * inch
    widths = [(w / total_weight) * available_width for w in weights]

    # Enforce minimums — redistribute if necessary
    for i in range(ncols):
        if widths[i] < min_col:
            widths[i] = min_col

    # Re-normalize to available width
    current_total = sum(widths)
    if current_total > 0:
        scale = available_width / current_total
        widths = [w * scale for w in widths]

    return widths


# ---------------------------------------------------------------------------
# Table builder
# ---------------------------------------------------------------------------

def _build_table(headers: list[str], rows: list[list[str]],
                 col_widths: list[float],
                 alignments: list[str] | None = None) -> Table:
    """Create a styled Table flowable."""
    # Wrap cell content in Paragraphs for text wrapping
    header_cells = [Paragraph(str(h), STYLES.TABLE_HEADER) for h in headers]
    body_rows = []
    for row in rows:
        cells = []
        for i, cell in enumerate(row):
            style = STYLES.TABLE_CELL_LEFT if (
                alignments and i < len(alignments) and alignments[i].upper() == "LEFT"
            ) else STYLES.TABLE_CELL
            cells.append(Paragraph(str(cell), style))
        body_rows.append(cells)

    table_data = [header_cells] + body_rows
    t = Table(table_data, colWidths=col_widths, hAlign="LEFT", repeatRows=1)

    style = base_table_style()

    # Apply per-column alignments
    if alignments:
        for i, align in enumerate(alignments):
            a = align.upper()
            if a in ("LEFT", "CENTER", "RIGHT"):
                style.add("ALIGN", (i, 1), (i, -1), a)

    t.setStyle(style)
    return t


# ---------------------------------------------------------------------------
# Row count summary
# ---------------------------------------------------------------------------

def _row_summary(rows: list, headers: list) -> list:
    """Build a small summary line below the table."""
    elements: list = []
    elements.append(Spacer(1, 10))
    summary = (
        f'<font name="{FONTS.FAMILY_BOLD}">{len(rows)}</font> rows  '
        f'&nbsp;|&nbsp;  '
        f'<font name="{FONTS.FAMILY_BOLD}">{len(headers)}</font> columns'
    )
    elements.append(Paragraph(summary, STYLES.SMALL))
    return elements


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def generate(data: dict[str, Any] | str, output_path: str = "table.pdf") -> str:
    """Generate a data-focused table PDF.

    Parameters
    ----------
    data : dict or JSON string
        Must contain ``headers`` (list[str]) and ``rows`` (list[list[str]]).
        Optional keys: ``title``, ``description``, ``date``,
        ``column_alignments``, ``footer_text``.
    output_path : str
        Destination file path.

    Returns
    -------
    str  -- absolute path of the generated PDF.
    """
    if isinstance(data, str):
        data = json.loads(data)

    title = data.get("title", "Data Table")
    description = data.get("description", "")
    date_str = data.get("date", str(date.today()))
    headers = data.get("headers", [])
    rows = data.get("rows", [])
    alignments = data.get("column_alignments")
    footer_text = data.get("footer_text", "")

    w, h = LETTER
    margin = SPACING.PAGE_MARGIN

    frame_first = Frame(
        margin, SPACING.FOOTER_HEIGHT + 10,
        w - 2 * margin,
        h - SPACING.HEADER_HEIGHT - SPACING.FOOTER_HEIGHT - 20,
        id="first",
    )
    frame_later = Frame(
        margin, SPACING.FOOTER_HEIGHT + 10,
        w - 2 * margin,
        h - margin - SPACING.FOOTER_HEIGHT - 10,
        id="later",
    )

    def on_first(canvas, doc):
        _draw_header(canvas, doc, title, description, date_str)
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

    available_width = w - 2 * margin
    col_widths = _compute_col_widths(headers, rows, available_width)

    story: list = [NextPageTemplate("Later")]

    # Build and add the table
    if headers or rows:
        story.append(Spacer(1, 8))
        story.append(_build_table(headers, rows, col_widths, alignments))
        story.extend(_row_summary(rows, headers))

    doc.build(story)
    return str(Path(output_path).resolve())
