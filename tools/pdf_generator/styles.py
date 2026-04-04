"""
Shared styling constants for all PDF templates.

Defines a cohesive, premium visual system: colors, fonts, spacing, and
reusable ReportLab paragraph/table styles so every generated PDF looks
consistent and polished.
"""

from reportlab.lib.colors import HexColor
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT, TA_JUSTIFY
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch, mm
from reportlab.platypus import TableStyle

# ---------------------------------------------------------------------------
# Color palette — modern, professional, dark-header + accent scheme
# ---------------------------------------------------------------------------

class COLORS:
    """Central color palette used across every template."""
    # Core
    PRIMARY       = HexColor("#1B2A4A")   # Deep navy — headers, emphasis
    PRIMARY_LIGHT = HexColor("#2C4270")   # Lighter navy
    SECONDARY     = HexColor("#3B82F6")   # Bright blue — accents, links
    ACCENT        = HexColor("#10B981")   # Emerald green — positive/highlight
    ACCENT_WARM   = HexColor("#F59E0B")   # Amber — warnings, snacks
    ACCENT_RED    = HexColor("#EF4444")   # Red — alerts, dinner

    # Neutrals
    WHITE         = HexColor("#FFFFFF")
    LIGHT_BG      = HexColor("#F8FAFC")   # Page-level background tint
    LIGHT_GRAY    = HexColor("#F1F5F9")   # Alternating rows, subtle bg
    MID_GRAY      = HexColor("#CBD5E1")   # Borders, dividers
    DARK_GRAY     = HexColor("#334155")   # Body text
    NEAR_BLACK    = HexColor("#0F172A")   # Headings text

    # Meal-plan specific
    BREAKFAST     = HexColor("#3B82F6")   # Blue
    LUNCH         = HexColor("#10B981")   # Green
    DINNER        = HexColor("#EF4444")   # Red
    SNACK         = HexColor("#F59E0B")   # Amber

    @classmethod
    def meal_color(cls, meal_type: str) -> HexColor:
        mapping = {
            "breakfast": cls.BREAKFAST,
            "lunch": cls.LUNCH,
            "dinner": cls.DINNER,
            "snack": cls.SNACK,
            "snacks": cls.SNACK,
        }
        return mapping.get(meal_type.lower(), cls.SECONDARY)


# ---------------------------------------------------------------------------
# Typography — fonts and sizes
# ---------------------------------------------------------------------------

class FONTS:
    """Font family and size constants. Uses Helvetica (built-in to ReportLab)
    for maximum compatibility — no extra font files needed."""
    FAMILY        = "Helvetica"
    FAMILY_BOLD   = "Helvetica-Bold"
    FAMILY_ITALIC = "Helvetica-Oblique"
    FAMILY_BI     = "Helvetica-BoldOblique"

    SIZE_TITLE    = 26
    SIZE_SUBTITLE = 14
    SIZE_HEADING  = 16
    SIZE_SUBHEAD  = 12
    SIZE_BODY     = 10
    SIZE_SMALL    = 8.5
    SIZE_TINY     = 7.5


# ---------------------------------------------------------------------------
# Spacing
# ---------------------------------------------------------------------------

class SPACING:
    """Margins, padding, and gaps in points."""
    PAGE_MARGIN    = 0.65 * inch
    SECTION_GAP    = 18       # Between major sections
    PARAGRAPH_GAP  = 6        # Between paragraphs
    CELL_PAD       = 8        # Table cell padding
    HEADER_HEIGHT  = 1.1 * inch
    FOOTER_HEIGHT  = 0.5 * inch


# ---------------------------------------------------------------------------
# Reusable ParagraphStyles
# ---------------------------------------------------------------------------

_base = getSampleStyleSheet()

def _ps(name, **kw):
    """Create a ParagraphStyle with sensible defaults."""
    defaults = dict(
        fontName=FONTS.FAMILY,
        fontSize=FONTS.SIZE_BODY,
        leading=FONTS.SIZE_BODY * 1.5,
        textColor=COLORS.DARK_GRAY,
        alignment=TA_LEFT,
        spaceAfter=SPACING.PARAGRAPH_GAP,
    )
    defaults.update(kw)
    return ParagraphStyle(name, **defaults)


class STYLES:
    """Ready-made ParagraphStyle instances for common elements."""

    TITLE = _ps(
        "PdfTitle",
        fontName=FONTS.FAMILY_BOLD,
        fontSize=FONTS.SIZE_TITLE,
        leading=FONTS.SIZE_TITLE * 1.2,
        textColor=COLORS.WHITE,
        alignment=TA_LEFT,
        spaceAfter=4,
    )

    SUBTITLE = _ps(
        "PdfSubtitle",
        fontName=FONTS.FAMILY,
        fontSize=FONTS.SIZE_SUBTITLE,
        leading=FONTS.SIZE_SUBTITLE * 1.4,
        textColor=HexColor("#CBD5E1"),
        alignment=TA_LEFT,
        spaceAfter=0,
    )

    HEADING = _ps(
        "PdfHeading",
        fontName=FONTS.FAMILY_BOLD,
        fontSize=FONTS.SIZE_HEADING,
        leading=FONTS.SIZE_HEADING * 1.35,
        textColor=COLORS.PRIMARY,
        spaceBefore=SPACING.SECTION_GAP,
        spaceAfter=8,
    )

    SUBHEADING = _ps(
        "PdfSubheading",
        fontName=FONTS.FAMILY_BOLD,
        fontSize=FONTS.SIZE_SUBHEAD,
        leading=FONTS.SIZE_SUBHEAD * 1.4,
        textColor=COLORS.PRIMARY_LIGHT,
        spaceBefore=10,
        spaceAfter=4,
    )

    BODY = _ps("PdfBody", alignment=TA_JUSTIFY)

    BODY_BOLD = _ps(
        "PdfBodyBold",
        fontName=FONTS.FAMILY_BOLD,
        alignment=TA_JUSTIFY,
    )

    SMALL = _ps(
        "PdfSmall",
        fontSize=FONTS.SIZE_SMALL,
        leading=FONTS.SIZE_SMALL * 1.4,
        textColor=COLORS.MID_GRAY,
    )

    BULLET = _ps(
        "PdfBullet",
        bulletIndent=12,
        leftIndent=24,
        spaceAfter=3,
    )

    TABLE_HEADER = _ps(
        "PdfTableHeader",
        fontName=FONTS.FAMILY_BOLD,
        fontSize=FONTS.SIZE_BODY,
        textColor=COLORS.WHITE,
        alignment=TA_CENTER,
    )

    TABLE_CELL = _ps(
        "PdfTableCell",
        fontSize=FONTS.SIZE_BODY,
        leading=FONTS.SIZE_BODY * 1.4,
        alignment=TA_CENTER,
    )

    TABLE_CELL_LEFT = _ps(
        "PdfTableCellLeft",
        fontSize=FONTS.SIZE_BODY,
        leading=FONTS.SIZE_BODY * 1.4,
        alignment=TA_LEFT,
    )

    FOOTER = _ps(
        "PdfFooter",
        fontName=FONTS.FAMILY,
        fontSize=FONTS.SIZE_TINY,
        textColor=COLORS.MID_GRAY,
        alignment=TA_CENTER,
    )


# ---------------------------------------------------------------------------
# Reusable TableStyle builders
# ---------------------------------------------------------------------------

def base_table_style(header_bg=None, row_alt_bg=None):
    """Return a TableStyle list with professional defaults.

    Parameters
    ----------
    header_bg : HexColor, optional
        Background for the first row. Defaults to COLORS.PRIMARY.
    row_alt_bg : HexColor, optional
        Alternating row background. Defaults to COLORS.LIGHT_GRAY.
    """
    hbg = header_bg or COLORS.PRIMARY
    alt = row_alt_bg or COLORS.LIGHT_GRAY

    cmds = [
        # Header row
        ("BACKGROUND",    (0, 0), (-1, 0), hbg),
        ("TEXTCOLOR",     (0, 0), (-1, 0), COLORS.WHITE),
        ("FONTNAME",      (0, 0), (-1, 0), FONTS.FAMILY_BOLD),
        ("FONTSIZE",      (0, 0), (-1, 0), FONTS.SIZE_BODY),
        ("BOTTOMPADDING", (0, 0), (-1, 0), SPACING.CELL_PAD),
        ("TOPPADDING",    (0, 0), (-1, 0), SPACING.CELL_PAD),

        # Body rows
        ("FONTNAME",      (0, 1), (-1, -1), FONTS.FAMILY),
        ("FONTSIZE",      (0, 1), (-1, -1), FONTS.SIZE_BODY),
        ("TOPPADDING",    (0, 1), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 1), (-1, -1), 6),
        ("LEFTPADDING",   (0, 0), (-1, -1), 10),
        ("RIGHTPADDING",  (0, 0), (-1, -1), 10),

        # Grid
        ("LINEBELOW",  (0, 0), (-1, 0), 1.2, COLORS.WHITE),
        ("LINEBELOW",  (0, 1), (-1, -2), 0.4, COLORS.MID_GRAY),
        ("LINEBELOW",  (0, -1), (-1, -1), 0.8, COLORS.MID_GRAY),

        # Alignment
        ("ALIGN",  (0, 0), (-1, -1), "CENTER"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),

        # Rounded-ish feel via row padding
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [COLORS.WHITE, alt]),
    ]
    return TableStyle(cmds)
