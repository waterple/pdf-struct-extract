"""Command-line interface for pdf-extract."""

import argparse
import sys

from .extract import extract_pdf


def main():
    parser = argparse.ArgumentParser(
        prog="pdf-extract",
        description="Extract structured Markdown from PDF with color annotations, "
                    "image markers, and table deduplication.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""\
examples:
  pdf-extract document.pdf output.md
  pdf-extract lecture.pdf notes.md --image-prefix lecture_img
  pdf-extract report.pdf report.md --no-dedup
  pdf-extract paper.pdf -  # output to stdout
""",
    )
    parser.add_argument(
        "pdf_path",
        help="Input PDF file path",
    )
    parser.add_argument(
        "output_path",
        help="Output markdown file path (use '-' for stdout)",
    )
    parser.add_argument(
        "--image-prefix",
        default=None,
        help="Prefix for image filename markers. When set, image position "
             "markers are included in the output.",
    )
    parser.add_argument(
        "--no-dedup",
        action="store_true",
        help="Disable table duplicate column removal",
    )
    parser.add_argument(
        "--dedup-threshold",
        type=float,
        default=0.8,
        help="Column similarity threshold for dedup (default: 0.8)",
    )
    parser.add_argument(
        "--quiet", "-q",
        action="store_true",
        help="Suppress statistics output",
    )

    args = parser.parse_args()

    # Handle stdout output
    output_path = None if args.output_path == "-" else args.output_path

    try:
        result = extract_pdf(
            args.pdf_path,
            output_path,
            image_prefix=args.image_prefix,
            no_dedup=args.no_dedup,
            dedup_threshold=args.dedup_threshold,
            quiet=args.quiet,
        )
    except FileNotFoundError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)

    # Write to stdout if requested
    if args.output_path == "-":
        sys.stdout.write(result["markdown"])


if __name__ == "__main__":
    main()
