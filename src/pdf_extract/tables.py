"""Table deduplication for markdown tables extracted from PDFs.

PDF tables with merged cells often produce duplicate columns when converted
to markdown. This module detects and removes such duplicates by comparing
adjacent column content.
"""

import re


def normalize_cell(cell):
    """Normalize cell content for comparison."""
    s = cell.strip()
    s = re.sub(r"<br\s*/?>", " ", s)
    s = re.sub(r"\s+", " ", s)
    return s


def dedup_table(table_str, threshold=0.8):
    """Remove duplicate columns from a markdown table.

    Merged cells in PDFs cause pymupdf4llm to repeat column content.
    This function detects adjacent columns with >= threshold identical
    content and removes the duplicates.

    Args:
        table_str: A markdown table as a string.
        threshold: Fraction of rows that must match to consider columns
                   as duplicates (default: 0.8).

    Returns:
        Deduplicated markdown table string.
    """
    lines = table_str.strip().split("\n")
    if len(lines) < 3:  # header + separator + at least 1 data row
        return table_str

    # Parse rows
    rows = []
    sep_idx = None
    for i, line in enumerate(lines):
        cells = line.split("|")
        # Remove empty strings from leading/trailing |
        if cells and cells[0].strip() == "":
            cells = cells[1:]
        if cells and cells[-1].strip() == "":
            cells = cells[:-1]
        rows.append(cells)
        if sep_idx is None and all(re.match(r"^\s*-+\s*$", c) for c in cells):
            sep_idx = i

    if sep_idx is None or len(rows) < 3:
        return table_str

    num_cols = len(rows[0])
    if num_cols <= 1:
        return table_str

    # Pad rows to uniform column count
    for row in rows:
        while len(row) < num_cols:
            row.append("")

    # Extract data rows (exclude separator)
    data_rows = [rows[i] for i in range(len(rows)) if i != sep_idx]
    if len(data_rows) < 2:
        return table_str

    # Compare adjacent column pairs
    keep_cols = [True] * num_cols
    col = 1
    while col < num_cols:
        same_count = 0
        total = len(data_rows)
        for row in data_rows:
            c1 = normalize_cell(row[col - 1])
            c2 = normalize_cell(row[col])
            # Empty cells count as duplicates
            if c1 == c2 or c2 == "":
                same_count += 1
            # Auto-generated headers (Col2, Col3, etc.) are always duplicates
            elif re.match(r"^Col\d+$", c2.strip()):
                same_count += 1
        if total > 0 and same_count / total >= threshold:
            keep_cols[col] = False
        col += 1

    # Reconstruct table with kept columns only
    kept_indices = [i for i, k in enumerate(keep_cols) if k]
    if len(kept_indices) == num_cols:
        return table_str  # No change

    result_lines = []
    for row in rows:
        filtered = [row[j] for j in kept_indices if j < len(row)]
        result_lines.append("|" + "|".join(filtered) + "|")

    return "\n".join(result_lines)


def apply_table_dedup(md_text, threshold=0.8):
    """Apply duplicate column removal to all tables in a markdown text.

    Detects table blocks (consecutive lines starting and ending with |)
    and applies dedup_table() to each.

    Args:
        md_text: Full markdown text string.
        threshold: Dedup threshold (passed to dedup_table).

    Returns:
        Markdown text with deduplicated tables.
    """
    lines = md_text.split("\n")
    result = []
    table_buffer = []

    def flush_table():
        if table_buffer:
            table_str = "\n".join(table_buffer)
            deduped = dedup_table(table_str, threshold)
            result.append(deduped)
            table_buffer.clear()

    for line in lines:
        stripped = line.strip()
        if stripped.startswith("|") and stripped.endswith("|"):
            table_buffer.append(line)
        else:
            flush_table()
            result.append(line)

    flush_table()
    return "\n".join(result)
