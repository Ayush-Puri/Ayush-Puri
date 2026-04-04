# PDF Generator — Usage Guide for Claude

This directory contains reusable, consistently styled PDF templates.
**Do not write PDF generation code from scratch.** Use these templates instead.

## Quick Reference

```python
from tools.pdf_generator.generate import generate_pdf

# Diet/meal plan
generate_pdf("diet", data_dict, "meal_plan.pdf")

# General document/report
generate_pdf("document", data_dict, "report.pdf")

# Data table
generate_pdf("table", data_dict, "data.pdf")
```

Or import individual modules:

```python
from tools.pdf_generator.diet_template import generate
generate(data, "meal_plan.pdf")
```

## CLI Usage

```bash
python -m tools.pdf_generator.generate diet --data '{"title": "..."}' --output plan.pdf
python -m tools.pdf_generator.generate document --file report_data.json --output report.pdf
python -m tools.pdf_generator.generate table --data '{"headers": [...], "rows": [...]}' --output table.pdf
```

---

## Template 1: Diet / Meal Plan

**Template name:** `diet`

### JSON Schema

```json
{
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
        {
            "type": "lunch",
            "name": "Chicken Rice Bowl",
            "items": ["200g chicken breast", "150g brown rice", "Mixed greens", "Tahini dressing"],
            "calories": 650,
            "macros": {"protein": 52, "carbs": 62, "fat": 18}
        },
        {
            "type": "snack",
            "name": "Afternoon Snack",
            "items": ["Greek yogurt", "30g almonds", "1 apple"],
            "calories": 350,
            "macros": {"protein": 22, "carbs": 30, "fat": 16}
        },
        {
            "type": "dinner",
            "name": "Salmon & Vegetables",
            "items": ["180g salmon fillet", "Roasted broccoli", "Sweet potato"],
            "calories": 630,
            "macros": {"protein": 48, "carbs": 50, "fat": 22}
        }
    ],
    "daily_totals": {"calories": 2150, "protein": 160, "carbs": 210, "fat": 68},
    "notes": ["Drink 3+ litres of water", "Take creatine post-workout"]
}
```

### Required Fields
- `meals` — array of meal objects

### Optional Fields
- `title` (default: "Meal Plan")
- `subtitle`
- `date` (default: today)
- `target_calories` — shows difference in summary table
- `daily_totals` — `{calories, protein, carbs, fat}`
- `notes` — array of strings

### Meal Object Fields
- `type` — one of: `breakfast`, `lunch`, `dinner`, `snack`/`snacks` (controls color)
- `name` — display name for the meal
- `items` — array of food items (strings)
- `calories` — number
- `macros` — `{protein, carbs, fat}` in grams

---

## Template 2: General Document

**Template name:** `document`

### JSON Schema

```json
{
    "title": "Q1 Performance Report",
    "subtitle": "Engineering Division",
    "date": "2026-04-04",
    "author": "Ayush Puri",
    "sections": [
        {
            "heading": "Executive Summary",
            "content": "This quarter we shipped three major features and improved uptime.\n\nThe team grew by two engineers and we completed our SOC-2 preparation."
        },
        {
            "heading": "Key Metrics",
            "content": "Below are the key performance indicators.",
            "table": {
                "headers": ["Metric", "Q4", "Q1", "Delta"],
                "rows": [
                    ["Uptime", "99.2%", "99.8%", "+0.6%"],
                    ["Deploy frequency", "12/wk", "18/wk", "+50%"],
                    ["P95 latency", "320ms", "180ms", "-44%"]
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
```

### Required Fields
- `sections` — array of section objects

### Optional Fields
- `title` (default: "Document")
- `subtitle`
- `date` (default: today)
- `author`
- `footer_text` — appears in bottom-left of every page

### Section Object Fields
All section fields are optional (use what you need):
- `heading` — section title with accent bar
- `content` — body text (supports `\n\n` for paragraph breaks)
- `bullets` — array of strings, rendered as bullet list
- `table` — `{headers: [...], rows: [[...], ...]}`

---

## Template 3: Data Table

**Template name:** `table`

### JSON Schema

```json
{
    "title": "Employee Directory",
    "description": "Full-time staff as of Q1 2026.",
    "date": "2026-04-04",
    "headers": ["Name", "Department", "Role", "Start Date", "Location"],
    "rows": [
        ["Alice Chen", "Engineering", "Staff Engineer", "2021-03-15", "San Francisco"],
        ["Bob Patel", "Design", "Senior Designer", "2022-01-10", "New York"],
        ["Carol Wu", "Product", "PM Lead", "2020-08-22", "Remote"],
        ["David Kim", "Engineering", "Backend Engineer", "2023-06-01", "San Francisco"]
    ],
    "column_alignments": ["LEFT", "LEFT", "LEFT", "CENTER", "CENTER"],
    "footer_text": "Internal use only"
}
```

### Required Fields
- `headers` — array of column header strings
- `rows` — array of arrays (each inner array = one row)

### Optional Fields
- `title` (default: "Data Table")
- `description`
- `date` (default: today)
- `column_alignments` — array of "LEFT", "CENTER", or "RIGHT" per column
- `footer_text`

---

## Styling System

All templates share styling from `styles.py`:

- **COLORS** — navy primary, blue accent, emerald green, amber, red. Meal-specific colors.
- **FONTS** — Helvetica family (built-in, no extra files needed).
- **SPACING** — consistent margins, gaps, padding.
- **STYLES** — pre-built ParagraphStyle objects (TITLE, HEADING, BODY, BULLET, etc.).
- **base_table_style()** — returns a TableStyle with header bg, alternating rows, clean grid.

To customize a specific PDF beyond the templates, import from `styles.py`:

```python
from tools.pdf_generator.styles import COLORS, FONTS, SPACING, STYLES, base_table_style
```

## Dependencies

Install with:
```bash
pip install -r tools/requirements.txt
```

Only requires `reportlab>=4.0`. No system-level dependencies needed on macOS.
