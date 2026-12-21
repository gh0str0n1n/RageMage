"""Command line: python -m scryfall_red [--force] [--format FORMAT] [-o FILE]"""

import argparse
import sys
from pathlib import Path

from . import fetcher, formatters, ranker


def parse_args(argv=None):
    parser = argparse.ArgumentParser(
        prog="python -m scryfall_red",
        description="List the top mono-red cards of each type by EDHREC rank.",
    )
    parser.add_argument("--force", action="store_true", help="download the card data even if it is current")
    parser.add_argument(
        "-f", "--format",
        choices=sorted(formatters.FORMATTERS),
        help="output format (default: inferred from --output's extension, otherwise text)",
    )
    parser.add_argument("-o", "--output", type=Path, help="write to this file instead of the terminal")
    args = parser.parse_args(argv)

    if args.format is None:
        if args.output is None:
            args.format = "text"
        else:
            args.format = formatters.EXTENSIONS.get(args.output.suffix.lower())
            if args.format is None:
                parser.error(
                    f"can't infer a format from '{args.output.name}'; "
                    f"use --format or one of: {', '.join(sorted(formatters.EXTENSIONS))}"
                )
    return args


def main(argv=None):
    args = parse_args(argv)
    updated_at, downloaded = fetcher.refresh(force=args.force)
    meta = {"updated_at": updated_at, "downloaded": downloaded}

    results = ranker.top_by_type(fetcher.iter_cards())
    output = formatters.FORMATTERS[args.format](formatters.to_rows(results), meta)

    if args.output is None:
        sys.stdout.write(output)
    else:
        # newline="" keeps the csv module's \r\n line endings as written.
        args.output.write_text(output, encoding="utf-8", newline="")
        print(f"Wrote {args.format} to {args.output}", file=sys.stderr)


if __name__ == "__main__":
    main()
