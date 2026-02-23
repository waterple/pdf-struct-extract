"""pdf-extract: PDF → structured Markdown with color annotations and table dedup.

Uses pymupdf4llm for structure-preserving conversion, PyMuPDF for color detection,
and optionally pymupdf-layout for GNN-based layout analysis.
"""

__version__ = "0.1.0"

from .extract import extract_pdf, has_layout_mode
from .colors import classify_color, extract_colored_spans
from .tables import dedup_table, apply_table_dedup
from .images import extract_image_markers

__all__ = [
    "extract_pdf",
    "has_layout_mode",
    "classify_color",
    "extract_colored_spans",
    "dedup_table",
    "apply_table_dedup",
    "extract_image_markers",
]
