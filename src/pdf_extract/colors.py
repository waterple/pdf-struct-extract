"""Color detection for PDF text spans.

Detects colored text (red, blue, orange) in PDF pages using PyMuPDF's
span-level color information. Adjacent same-color spans are merged into
phrases for cleaner output.
"""

import re


# Default color classification thresholds (RGB 0-1 range)
DEFAULT_COLOR_RULES = {
    "red": lambda r, g, b: r > 0.6 and g < 0.3 and b < 0.3,
    "blue": lambda r, g, b: r < 0.3 and g < 0.3 and b > 0.6,
    "orange": lambda r, g, b: r > 0.6 and 0.15 < g < 0.7 and b < 0.3,
}

# Emoji icons for color annotations in markdown
COLOR_ICONS = {
    "red": "\U0001f534",      # 🔴
    "blue": "\U0001f535",     # 🔵
    "orange": "\U0001f7e0",   # 🟠
    "green": "\U0001f7e2",    # 🟢
    "purple": "\U0001f7e3",   # 🟣
    "yellow": "\U0001f7e1",   # 🟡
}


def int_to_rgb(color_int):
    """Convert PyMuPDF integer color to (r, g, b) tuple in 0-1 range."""
    r = ((color_int >> 16) & 0xFF) / 255.0
    g = ((color_int >> 8) & 0xFF) / 255.0
    b = (color_int & 0xFF) / 255.0
    return (r, g, b)


def classify_color(r, g, b, rules=None):
    """Classify an RGB color into a named category.

    Args:
        r, g, b: Color components in 0-1 range.
        rules: Optional dict of {name: lambda(r,g,b) -> bool}.
               Defaults to red/blue/orange detection.

    Returns:
        Color name string or None if no match.
    """
    if rules is None:
        rules = DEFAULT_COLOR_RULES
    for name, test in rules.items():
        if test(r, g, b):
            return name
    return None


def extract_colored_spans(page, rules=None, min_length=2):
    """Extract colored text spans from a PDF page.

    Merges adjacent same-color spans within each line into phrases.

    Args:
        page: PyMuPDF page object.
        rules: Optional color classification rules.
        min_length: Minimum character length for a span to be included.

    Returns:
        Dict mapping color names to lists of text strings.
        e.g. {"red": ["important text", ...], "blue": [...]}
    """
    if rules is None:
        rules = DEFAULT_COLOR_RULES

    result = {name: [] for name in rules}
    blocks = page.get_text("dict")["blocks"]

    for block in blocks:
        if "lines" not in block:
            continue
        for line in block["lines"]:
            current_color = None
            current_text = []

            for span in line["spans"]:
                text = span["text"].strip()
                if not text:
                    continue
                r, g, b = int_to_rgb(span["color"])
                color = classify_color(r, g, b, rules)

                if color and color == current_color:
                    current_text.append(text)
                else:
                    if current_color and current_text:
                        merged = " ".join(current_text)
                        if len(merged) >= min_length:
                            result[current_color].append(merged)
                    current_color = color
                    current_text = [text] if color else []

            if current_color and current_text:
                merged = " ".join(current_text)
                if len(merged) >= min_length:
                    result[current_color].append(merged)

    return result


def format_color_block(color_spans, page_num, icons=None):
    """Format colored spans as a markdown blockquote.

    Args:
        color_spans: Dict from extract_colored_spans().
        page_num: 1-indexed page number for display.
        icons: Optional dict mapping color names to emoji strings.

    Returns:
        Formatted markdown string, or empty string if no colors found.
    """
    if icons is None:
        icons = COLOR_ICONS

    has_any = any(spans for spans in color_spans.values())
    if not has_any:
        return ""

    lines = [f"> **[Color highlights - Page {page_num}]**"]
    for color, spans in color_spans.items():
        icon = icons.get(color, "")
        for text in spans:
            lines.append(f"> {icon} {text}")
    lines.append("")
    return "\n".join(lines)
