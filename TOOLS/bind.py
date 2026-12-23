#!/usr/bin/env python3
"""Bind finished page images into PDF, CBZ, and fixed-layout EPUB files."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from novel_to_comic.bind import bind_pages
from novel_to_comic.config import load_preferences


def main() -> int:
    parser = argparse.ArgumentParser(description="Bind page directories into PDF, CBZ, and EPUB with a final copyright page.")
    parser.add_argument("page_dirs", nargs="+", help="One or more directories containing finished readable page images, usually chapters/chNN/finished-pages")
    parser.add_argument("--out", default="output", help="Output directory")
    parser.add_argument("--book-slug", required=True, help="Output file slug without extension")
    parser.add_argument("--title", help="Publication title for metadata (defaults to the output slug)")
    parser.add_argument("--preferences", type=Path, default=Path("config/user-preferences.json"), help="Project preferences file")
    parser.add_argument("--author", help="Copyright author (defaults to outputs.copyright.author)")
    parser.add_argument("--year", type=int, help="Copyright year (defaults to outputs.copyright.year or the current year)")
    args = parser.parse_args()

    preferences = load_preferences(args.preferences) if args.preferences.is_file() else {}
    copyright_config = preferences.get("outputs", {}).get("copyright", {})
    author = args.author if args.author is not None else copyright_config.get("author")
    if not isinstance(author, str) or not author.strip():
        parser.error("set outputs.copyright.author in the project preferences or pass --author")
    year = args.year if args.year is not None else copyright_config.get("year")
    try:
        result = bind_pages(
            args.page_dirs, args.out, args.book_slug, author=author, year=year, title=args.title,
            language=preferences.get("project", {}).get("target_language", "en"),
            reading_direction=preferences.get("comic", {}).get("reading_direction", "left-to-right"),
        )
    except ValueError as error:
        parser.error(str(error))
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
