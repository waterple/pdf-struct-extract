"""Image position marker extraction from PDF pages.

Identifies images in PDF pages and generates position markers that can be
inserted into the extracted markdown. Uses the same filtering logic as
typical image extraction scripts (min size, background exclusion).
"""


def extract_image_markers(page, page_num, prefix, min_size=50, bg_threshold=0.95):
    """Extract image position markers from a PDF page.

    Args:
        page: PyMuPDF page object.
        page_num: 0-indexed page number (PyMuPDF convention).
        prefix: Filename prefix for image markers.
        min_size: Minimum width/height in pixels to include (default: 50).
        bg_threshold: Exclude images covering this fraction of page (default: 0.95).

    Returns:
        List of marker strings, e.g.:
        ["[Image: p.1 - img0 (800x600)] -> prefix_p0_img0.png"]
    """
    markers = []
    images = page.get_images(full=True)
    page_rect = page.rect
    page_w, page_h = page_rect.width, page_rect.height

    for img_idx, img_info in enumerate(images):
        xref = img_info[0]
        try:
            base_image = page.parent.extract_image(xref)
        except Exception:
            continue
        if not base_image:
            continue

        w, h = base_image["width"], base_image["height"]

        # Skip tiny images (icons, decorations)
        if w < min_size or h < min_size:
            continue
        # Skip full-page background images
        if w >= page_w * bg_threshold and h >= page_h * bg_threshold:
            continue

        filename = f"{prefix}_p{page_num}_img{img_idx}.png"
        markers.append(
            f"[Image: p.{page_num + 1} - img{img_idx} ({w}x{h})] -> {filename}"
        )

    return markers
