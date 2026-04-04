"""
CLI entry point for PDF generation.

Usage (command line)
--------------------
    python -m tools.pdf_generator.generate diet   --data '{"title":"..."}' --output diet.pdf
    python -m tools.pdf_generator.generate document --data '{"title":"..."}' --output report.pdf
    python -m tools.pdf_generator.generate table   --data '{"title":"..."}' --output data.pdf

    # Or read data from a JSON file:
    python -m tools.pdf_generator.generate diet --file plan.json --output diet.pdf

Usage (import)
--------------
    from tools.pdf_generator.generate import generate_pdf
    generate_pdf("diet", data_dict, "output.pdf")
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from tools.pdf_generator import diet_template, document_template, table_template

TEMPLATES = {
    "diet": diet_template,
    "document": document_template,
    "table": table_template,
}

DEFAULT_OUTPUTS = {
    "diet": "diet_plan.pdf",
    "document": "document.pdf",
    "table": "table.pdf",
}


def generate_pdf(template_name: str, data: dict[str, Any] | str, output_path: str | None = None) -> str:
    """Generate a PDF using the named template.

    Parameters
    ----------
    template_name : str
        One of "diet", "document", "table".
    data : dict or JSON string
        Structured data for the template.
    output_path : str, optional
        Where to save the PDF. Defaults to a sensible name per template.

    Returns
    -------
    str -- absolute path of the generated PDF.

    Raises
    ------
    ValueError
        If the template name is not recognized.
    """
    template_name = template_name.lower().strip()
    if template_name not in TEMPLATES:
        available = ", ".join(sorted(TEMPLATES))
        raise ValueError(
            f"Unknown template '{template_name}'. Available: {available}"
        )

    if output_path is None:
        output_path = DEFAULT_OUTPUTS[template_name]

    module = TEMPLATES[template_name]
    return module.generate(data, output_path)


def main(argv: list[str] | None = None) -> None:
    """Parse CLI args and generate the PDF."""
    parser = argparse.ArgumentParser(
        prog="pdf_generator",
        description="Generate beautifully styled PDFs from structured data.",
    )
    parser.add_argument(
        "template",
        choices=sorted(TEMPLATES),
        help="Template type: diet, document, or table.",
    )
    parser.add_argument(
        "--data",
        type=str,
        default=None,
        help="JSON string with the template data.",
    )
    parser.add_argument(
        "--file",
        type=str,
        default=None,
        help="Path to a JSON file with the template data (alternative to --data).",
    )
    parser.add_argument(
        "--output", "-o",
        type=str,
        default=None,
        help="Output PDF file path. Defaults to <template>.pdf.",
    )

    args = parser.parse_args(argv)

    # Load data
    if args.file:
        file_path = Path(args.file)
        if not file_path.exists():
            print(f"Error: file not found: {args.file}", file=sys.stderr)
            sys.exit(1)
        data = json.loads(file_path.read_text(encoding="utf-8"))
    elif args.data:
        try:
            data = json.loads(args.data)
        except json.JSONDecodeError as exc:
            print(f"Error: invalid JSON in --data: {exc}", file=sys.stderr)
            sys.exit(1)
    else:
        print("Error: provide either --data or --file.", file=sys.stderr)
        sys.exit(1)

    output = generate_pdf(args.template, data, args.output)
    print(f"PDF generated: {output}")


if __name__ == "__main__":
    main()
