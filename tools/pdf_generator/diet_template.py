"""
Diet / Meal Plan PDF generator.

Produces a beautifully styled PDF with color-coded meal sections, macro
summaries, calorie tracking, and notes.

Quick start
-----------
    from tools.pdf_generator.diet_template import generate

    data = {
        "title": "Weekly Meal Plan",
        "subtitle": "High-Protein Cut — Week 3",
        "date": "2026-04-04",
        "target_calories": 2200,
        "meals": [
            {
                "type": "breakfast",
                "name": "Protein Oats",
                "items": ["80g oats", "1 scoop whey", "1 banana", "10g almond butter"],
                "calories": 520,
                "macros": {"protein": 38, "carbs": 68, "fat": 12}
            },
            ...
        ],
        "daily_totals": {"calories": 2150, "protein": 180, "carbs": 210, "fat": 62},
        "notes": ["Drink 3+ litres of water", "Take creatine post-workout"]
    }
    generate(data, "meal_plan.pdf")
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
    PageBreak,
    PageTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
)

from tools.pdf_generator.styles import COLORS, FONTS, SPACING, STYLES, base_table_style


# ---------------------------------------------------------------------------
# Page templates (header + footer drawn on every page)
# ---------------------------------------------------------------------------

def _draw_header(canvas, doc, title: str, subtitle: str, date_str: str):
    """Draw the premium dark header band on page 1."""
    w, h = doc.pagesize
    hh = SPACING.HEADER_HEIGHT

    # Notebook yellow page background
    canvas.saveState()
    canvas.setFillColor(COLORS.LIGHT_BG)
    canvas.rect(0, 0, w, h, fill=True, stroke=False)

    # Header rectangle
    canvas.setFillColor(COLORS.PRIMARY)
    canvas.rect(0, h - hh, w, hh, fill=True, stroke=False)

    # Accent bar at bottom of header
    canvas.setFillColor(COLORS.SECONDARY)
    canvas.rect(0, h - hh, w, 3, fill=True, stroke=False)

    # Title
    canvas.setFillColor(COLORS.WHITE)
    canvas.setFont(FONTS.FAMILY_BOLD, FONTS.SIZE_TITLE)
    canvas.drawString(SPACING.PAGE_MARGIN, h - 42, title)

    # Subtitle
    if subtitle:
        canvas.setFillColor(COLORS.MID_GRAY)
        canvas.setFont(FONTS.FAMILY, FONTS.SIZE_SUBTITLE)
        canvas.drawString(SPACING.PAGE_MARGIN, h - 62, subtitle)

    # Date — right-aligned
    canvas.setFillColor(COLORS.MID_GRAY)
    canvas.setFont(FONTS.FAMILY, FONTS.SIZE_SMALL)
    canvas.drawRightString(w - SPACING.PAGE_MARGIN, h - 42, date_str)

    canvas.restoreState()


def _draw_footer(canvas, doc):
    """Page number footer on every page."""
    w, _ = doc.pagesize
    canvas.saveState()
    canvas.setFillColor(COLORS.MID_GRAY)
    canvas.setFont(FONTS.FAMILY, FONTS.SIZE_TINY)
    canvas.drawCentredString(w / 2, 22, f"Page {doc.page}")
    # Thin rule
    canvas.setStrokeColor(COLORS.MID_GRAY)
    canvas.setLineWidth(0.4)
    canvas.line(SPACING.PAGE_MARGIN, 34, w - SPACING.PAGE_MARGIN, 34)
    canvas.restoreState()


# ---------------------------------------------------------------------------
# Content builders
# ---------------------------------------------------------------------------

def _meal_section(meal: dict) -> list:
    """Build flowables for one meal section."""
    elements: list = []
    meal_type = meal.get("type", "meal").capitalize()
    color = COLORS.meal_color(meal.get("type", ""))
    name = meal.get("name", meal_type)

    # Meal heading with colored left bar (using a single-cell table trick)
    heading_text = f'<font color="#{color.hexval()[2:]}">\u25cf</font>  ' \
                   f'<b>{meal_type}</b>  —  {name}'
    heading_para = Paragraph(heading_text, STYLES.SUBHEADING)
    elements.append(Spacer(1, 10))
    elements.append(heading_para)

    # Items list
    for item in meal.get("items", []):
        bullet = Paragraph(f"\u2022  {item}", STYLES.BODY)
        elements.append(bullet)

    # Compact macro + calorie line
    cals = meal.get("calories", "—")
    macros = meal.get("macros", {})
    p = macros.get("protein", "—")
    c = macros.get("carbs", "—")
    f = macros.get("fat", "—")
    summary = (
        f'<font name="{FONTS.FAMILY_BOLD}">Calories:</font> {cals} kcal'
        f'  &nbsp;|&nbsp;  '
        f'<font name="{FONTS.FAMILY_BOLD}">P:</font> {p}g'
        f'  &nbsp;<font name="{FONTS.FAMILY_BOLD}">C:</font> {c}g'
        f'  &nbsp;<font name="{FONTS.FAMILY_BOLD}">F:</font> {f}g'
    )
    elements.append(Spacer(1, 4))
    elements.append(Paragraph(summary, STYLES.SMALL))

    # Thin divider
    elements.append(Spacer(1, 6))
    return elements


def _macro_summary_table(data: dict) -> list:
    """Build macro nutrient summary table."""
    elements: list = []
    totals = data.get("daily_totals", {})
    target = data.get("target_calories")

    elements.append(Spacer(1, SPACING.SECTION_GAP))
    elements.append(Paragraph("Daily Summary", STYLES.HEADING))

    headers = ["Metric", "Amount"]
    rows = [
        ["Total Calories", f'{totals.get("calories", "—")} kcal'],
        ["Protein", f'{totals.get("protein", "—")} g'],
        ["Carbohydrates", f'{totals.get("carbs", "—")} g'],
        ["Fat", f'{totals.get("fat", "—")} g'],
    ]
    if target:
        rows.append(["Target Calories", f"{target} kcal"])
        diff = totals.get("calories", 0) - target
        sign = "+" if diff > 0 else ""
        rows.append(["Difference", f"{sign}{diff} kcal"])

    table_data = [headers] + rows
    col_widths = [2.8 * inch, 2.2 * inch]
    t = Table(table_data, colWidths=col_widths, hAlign="LEFT")
    style = base_table_style(header_bg=COLORS.PRIMARY)
    # Left-align first column body
    style.add("ALIGN", (0, 1), (0, -1), "LEFT")
    t.setStyle(style)
    elements.append(t)
    return elements


def _notes_section(notes: list[str]) -> list:
    """Build notes section."""
    if not notes:
        return []
    elements: list = []
    elements.append(Spacer(1, SPACING.SECTION_GAP))
    elements.append(Paragraph("Notes", STYLES.HEADING))
    for note in notes:
        elements.append(Paragraph(f"\u2022  {note}", STYLES.BULLET))
    return elements


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def generate(data: dict[str, Any] | str, output_path: str = "diet_plan.pdf") -> str:
    """Generate a diet/meal plan PDF.

    Parameters
    ----------
    data : dict or JSON string
        Structured meal plan data. See module docstring for schema.
    output_path : str
        Destination file path.

    Returns
    -------
    str  — absolute path of the generated PDF.
    """
    if isinstance(data, str):
        data = json.loads(data)

    title = data.get("title", "Meal Plan")
    subtitle = data.get("subtitle", "")
    date_str = data.get("date", str(date.today()))
    meals = data.get("meals", [])
    notes = data.get("notes", [])

    w, h = LETTER
    margin = SPACING.PAGE_MARGIN

    # Frames — page 1 has room below header; later pages use full area
    frame_first = Frame(
        margin,
        SPACING.FOOTER_HEIGHT + 10,
        w - 2 * margin,
        h - SPACING.HEADER_HEIGHT - SPACING.FOOTER_HEIGHT - 20,
        id="first",
    )
    frame_later = Frame(
        margin,
        SPACING.FOOTER_HEIGHT + 10,
        w - 2 * margin,
        h - margin - SPACING.FOOTER_HEIGHT - 10,
        id="later",
    )

    def on_first(canvas, doc):
        _draw_header(canvas, doc, title, subtitle, date_str)
        _draw_footer(canvas, doc)

    def on_later(canvas, doc):
        w, h = doc.pagesize
        canvas.saveState()
        canvas.setFillColor(COLORS.LIGHT_BG)
        canvas.rect(0, 0, w, h, fill=True, stroke=False)
        canvas.restoreState()
        _draw_footer(canvas, doc)

    doc = BaseDocTemplate(
        output_path,
        pagesize=LETTER,
        leftMargin=margin,
        rightMargin=margin,
        topMargin=margin,
        bottomMargin=margin,
    )
    doc.addPageTemplates([
        PageTemplate(id="First", frames=[frame_first], onPage=on_first),
        PageTemplate(id="Later", frames=[frame_later], onPage=on_later),
    ])

    # Build story
    story: list = []

    # Meals
    for meal in meals:
        story.extend(_meal_section(meal))

    # Macro summary
    story.extend(_macro_summary_table(data))

    # Notes
    story.extend(_notes_section(notes))

    # Switch to "Later" template after first page
    story.insert(0, NextPageTemplate("Later"))

    doc.build(story)
    return str(Path(output_path).resolve())
