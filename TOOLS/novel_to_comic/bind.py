"""Bind finished page images into PDF, CBZ, and EPUB outputs."""

from __future__ import annotations

from datetime import date
from pathlib import Path
import re
from tempfile import TemporaryDirectory
import zipfile

from PIL import Image, ImageDraw, ImageFont

from .epub import write_epub

EXPORT_FORMATS = ("pdf", "cbz", "epub")
PAGE_FILENAME = re.compile(r"page-(\d+)\.(png|jpe?g)", re.IGNORECASE)


def bind_pages(
    page_dirs: list[str | Path],
    output_dir: str | Path,
    book_slug: str,
    *,
    author: str,
    year: int | None = None,
    title: str | None = None,
    language: str = "en",
    reading_direction: str = "left-to-right",
) -> dict[str, str]:
    pages = _collect_pages(page_dirs)
    if not pages:
        raise ValueError("No page images found to bind")
    author = author.strip()
    if not author:
        raise ValueError("An author is required for the copyright page")
    year = date.today().year if year is None else year
    if type(year) is not int or not 1000 <= year <= 9999:
        raise ValueError("Copyright year must be a four-digit integer")
    if reading_direction not in ("left-to-right", "right-to-left"):
        raise ValueError("Reading direction must be left-to-right or right-to-left")
    title = title or book_slug
    copyright_notice = f"© {year} {author}"
    has_cover = int(pages[0].stem.split("-", 1)[1]) == 0
    first_number = 0 if has_cover else 1

    target = Path(output_dir)
    target.mkdir(parents=True, exist_ok=True)
    outputs = {fmt: target / f"{book_slug}.{fmt}" for fmt in EXPORT_FORMATS}
    with TemporaryDirectory(prefix=".bind-", dir=target) as staging_dir:
        stage = Path(staging_dir)
        closing_page = stage / f"page-{len(pages) + first_number:03d}.png"
        _write_copyright_page(pages[-1], closing_page, copyright_notice)
        pages.append(closing_page)
        staged = {fmt: stage / path.name for fmt, path in outputs.items()}
        _write_pdf(pages, staged["pdf"], title, author, copyright_notice, has_cover)
        _write_cbz(pages, staged["cbz"], first_number)
        write_epub(
            pages, staged["epub"], title=title, author=author, language=language,
            copyright_notice=copyright_notice, has_cover=has_cover,
            page_progression="rtl" if reading_direction == "right-to-left" else "ltr",
        )
        for fmt, path in outputs.items():
            staged[fmt].replace(path)

    return {**{fmt: str(path) for fmt, path in outputs.items()}, "page_count": str(len(pages))}


def _collect_pages(page_dirs: list[str | Path]) -> list[Path]:
    pages: list[Path] = []
    for page_dir in page_dirs:
        numbered = []
        for path in Path(page_dir).glob("page-*"):
            match = PAGE_FILENAME.fullmatch(path.name)
            if match and path.is_file():
                numbered.append((int(match[1]), path))
        pages.extend(path for _, path in sorted(numbered))
    return pages


def _write_copyright_page(last_page: Path, output_path: Path, notice: str) -> None:
    with Image.open(last_page) as image:
        width, height = image.size
    with Image.new("RGB", (width, height), "white") as sheet:
        draw = ImageDraw.Draw(sheet)
        font_size = max(1, round(width * 0.021))
        font = ImageFont.load_default(size=font_size)
        text_width = draw.textlength(notice, font=font)
        if text_width > width * 0.8:
            font = ImageFont.load_default(size=max(1, int(font_size * width * 0.8 / text_width)))
        draw.text(
            (width / 2, height * 0.95), notice,
            font=font, anchor="mb", fill="black",
        )
        sheet.save(output_path)


def _write_pdf(
    pages: list[Path], pdf_path: Path, title: str, author: str,
    copyright_notice: str, has_cover: bool,
) -> None:
    options = {"title": title, "author": author, "subject": copyright_notice}
    if has_cover:
        options.update(resolution=300, quality=95, subsampling=0)
    images: list[Image.Image] = []
    try:
        for page in pages:
            with Image.open(page) as image:
                images.append(image.convert("RGB"))
        first, rest = images[0], images[1:]
        first.save(pdf_path, save_all=True, append_images=rest, **options)
    finally:
        for image in images:
            image.close()


def _write_cbz(pages: list[Path], cbz_path: Path, first_number: int) -> None:
    with zipfile.ZipFile(cbz_path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for index, page in enumerate(pages, start=first_number):
            archive.write(page, arcname=f"page-{index:03d}{page.suffix.lower()}")
