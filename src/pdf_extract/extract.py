"""Core PDF extraction pipeline.

Combines pymupdf4llm markdown conversion with color annotations,
image position markers, and table deduplication.
"""

import os
import re
import sys

# Import pymupdf.layout BEFORE pymupdf4llm to activate GNN layout mode
try:
    import pymupdf.layout
    _HAS_LAYOUT = True
except ImportError:
    _HAS_LAYOUT = False

import fitz  # PyMuPDF
import pymupdf4llm

from .colors import extract_colored_spans, format_color_block
from .images import extract_image_markers
from .tables import apply_table_dedup


def has_layout_mode():
    """Check if pymupdf-layout is available for enhanced layout analysis."""
    return _HAS_LAYOUT


def extract_pdf(
    pdf_path,
    output_path=None,
    *,
    image_prefix=None,
    no_dedup=False,
    dedup_threshold=0.8,
    color_rules=None,
    quiet=False,
):
    """Extract structured markdown from a PDF with color annotations.

    Args:
        pdf_path: Path to the input PDF file.
        output_path: Path to write the output markdown. If None, returns
                     the markdown string without writing to disk.
        image_prefix: Prefix for image filename markers. If None, image
                      markers are omitted.
        no_dedup: If True, skip table duplicate column removal.
        dedup_threshold: Fraction threshold for column dedup (default: 0.8).
        color_rules: Optional dict of color classification rules.
                     See colors.py for format.
        quiet: If True, suppress statistics output.

    Returns:
        dict with keys:
            - "markdown": The extracted markdown string.
            - "stats": Dict with extraction statistics.
    """
    if not os.path.exists(pdf_path):
        raise FileNotFoundError(f"PDF not found: {pdf_path}")

    doc = fitz.open(pdf_path)
    num_pages = len(doc)

    # Phase A: Per-page metadata extraction
    page_colors = {}
    page_images = {}

    for pn in range(num_pages):
        page = doc[pn]
        page_colors[pn] = extract_colored_spans(page, rules=color_rules)
        if image_prefix:
            page_images[pn] = extract_image_markers(page, pn, image_prefix)

    # Phase B: Markdown conversion via pymupdf4llm
    raw_md = pymupdf4llm.to_markdown(doc)

    doc.close()

    # Phase C: Insert color annotations and image markers
    lines = raw_md.split("\n")
    result_lines = []

    for line in lines:
        result_lines.append(line)

        # Detect page number lines
        # Legacy mode: standalone number ("1", "2", ...)
        # Layout mode: "- N -" format ("- 1 -", "- 2 -", ...)
        stripped = line.strip()
        pg_match = re.match(r'^-?\s*(\d+)\s*-?$', stripped)
        if pg_match and len(stripped) <= 10:
            pg_display = int(pg_match.group(1))
            pg_idx = pg_display - 1  # 0-indexed

            # Insert color annotations
            if pg_idx in page_colors:
                color_block = format_color_block(page_colors[pg_idx], pg_display)
                if color_block:
                    result_lines.append("")
                    result_lines.append(color_block)

            # Insert image markers
            if pg_idx in page_images and page_images[pg_idx]:
                result_lines.append("")
                for marker in page_images[pg_idx]:
                    result_lines.append(marker)
                result_lines.append("")

    enhanced_md = "\n".join(result_lines)

    # Phase D: Table duplicate column removal
    if not no_dedup:
        enhanced_md = apply_table_dedup(enhanced_md, dedup_threshold)

    # Phase E: Collapse excessive blank lines (3+ -> 2)
    enhanced_md = re.sub(r"\n{4,}", "\n\n\n", enhanced_md)

    # Compute statistics
    stats = {
        "pages": num_pages,
        "layout_mode": _HAS_LAYOUT,
        "chars": len(enhanced_md),
        "lines": enhanced_md.count("\n"),
        "colors": {},
        "images": 0,
    }
    for color in page_colors.get(0, {}).keys():
        stats["colors"][color] = sum(
            len(page_colors[p].get(color, [])) for p in page_colors
        )
    stats["images"] = sum(len(page_images.get(p, [])) for p in range(num_pages))

    # Phase F: Write output
    if output_path:
        os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(enhanced_md)

    # Print statistics
    if not quiet:
        print(f"Extracted: {output_path or '(in-memory)'}", file=sys.stderr)
        print(f"  Pages: {num_pages}, Layout mode: {'ON' if _HAS_LAYOUT else 'OFF'}", file=sys.stderr)
        print(f"  Output: {stats['chars']:,} chars, {stats['lines']} lines", file=sys.stderr)
        color_parts = [f"{v} {k}" for k, v in stats["colors"].items() if v > 0]
        if color_parts:
            print(f"  Colors: {', '.join(color_parts)}", file=sys.stderr)
        if image_prefix:
            print(f"  Images: {stats['images']} markers", file=sys.stderr)

    return {"markdown": enhanced_md, "stats": stats}
