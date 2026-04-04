"""
Reusable PDF generation toolkit with consistently beautiful styling.

Usage:
    from tools.pdf_generator import diet_template, document_template, table_template
    from tools.pdf_generator.styles import COLORS, FONTS

Templates:
    - diet_template.generate(data, output_path)     -- Meal plans, diet reports
    - document_template.generate(data, output_path)  -- Reports, summaries, plans
    - table_template.generate(data, output_path)     -- Data tables, spreadsheets
"""

from tools.pdf_generator import diet_template, document_template, table_template

__all__ = ["diet_template", "document_template", "table_template"]
