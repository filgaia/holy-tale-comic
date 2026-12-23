"""Package comic page images as a fixed-layout EPUB 3 publication."""

from datetime import datetime, timezone
from html import escape
from pathlib import Path
from uuid import NAMESPACE_URL, uuid5
import zipfile

from PIL import Image


def write_epub(
    pages: list[Path], output: Path, *, title: str, author: str, language: str,
    copyright_notice: str, has_cover: bool, page_progression: str,
) -> None:
    book_id = uuid5(NAMESPACE_URL, f"novel-to-comic:{author}:{language}:{title}")
    modified = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    title, author, language, copyright_notice = map(escape, (title, author, language, copyright_notice))
    spanish = language.split("-")[0].lower() == "es"
    page_label = "Página" if spanish else "Page"
    contents_label = "Contenido" if spanish else "Contents"
    closing_label = "Créditos" if spanish else "Copyright"
    manifest = ['<item id="nav" href="nav.xhtml" media-type="application/xhtml+xml" properties="nav"/>']
    spine = []
    first_number = 0 if has_cover else 1

    with zipfile.ZipFile(output, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("mimetype", "application/epub+zip", compress_type=zipfile.ZIP_STORED)
        archive.writestr("META-INF/container.xml", """<?xml version="1.0" encoding="UTF-8"?>
<container xmlns="urn:oasis:names:tc:opendocument:xmlns:container" version="1.0">
  <rootfiles>
    <rootfile full-path="EPUB/comic.opf" media-type="application/oebps-package+xml"/>
  </rootfiles>
</container>
""")
        for number, page in enumerate(pages, start=first_number):
            page_id = f"page-{number:03d}"
            suffix = page.suffix.lower()
            image_href = page_id + suffix
            page_href = page_id + ".xhtml"
            is_cover = has_cover and number == 0
            is_closing = number == len(pages) - 1 + first_number
            label = title if is_cover else closing_label if is_closing else f"{page_label} {number}"
            alt = copyright_notice if is_closing else label
            mime = "image/png" if suffix == ".png" else "image/jpeg"
            cover_property = ' properties="cover-image"' if is_cover else ""
            manifest.extend([
                f'<item id="img-{number}" href="{image_href}" media-type="{mime}"{cover_property}/>',
                f'<item id="{page_id}" href="{page_href}" media-type="application/xhtml+xml"/>',
            ])
            spine.append(f'<itemref idref="{page_id}"/>')
            with Image.open(page) as image:
                width, height = image.size
            archive.write(page, f"EPUB/{image_href}")
            archive.writestr(f"EPUB/{page_href}", f"""<?xml version="1.0" encoding="UTF-8"?>
<html xmlns="http://www.w3.org/1999/xhtml" xml:lang="{language}" lang="{language}">
  <head>
    <title>{label}</title>
    <meta name="viewport" content="width={width}, height={height}"/>
  </head>
  <body style="margin: 0; background: white">
    <img style="display: block" width="{width}" height="{height}" src="{image_href}" alt="{alt}"/>
  </body>
</html>
""")

        archive.writestr("EPUB/nav.xhtml", f"""<?xml version="1.0" encoding="UTF-8"?>
<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops"
      xml:lang="{language}" lang="{language}">
  <head><title>{contents_label}</title></head>
  <body>
    <nav epub:type="toc">
      <h1>{contents_label}</h1>
      <ol>
        <li><a href="page-{first_number:03d}.xhtml">{title}</a></li>
        <li><a href="{page_href}">{closing_label}</a></li>
      </ol>
    </nav>
  </body>
</html>
""")
        archive.writestr("EPUB/comic.opf", f"""<?xml version="1.0" encoding="UTF-8"?>
<package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="book-id" xml:lang="{language}">
  <metadata xmlns:dc="http://purl.org/dc/elements/1.1/">
    <dc:identifier id="book-id">urn:uuid:{book_id}</dc:identifier>
    <dc:title>{title}</dc:title>
    <dc:creator>{author}</dc:creator>
    <dc:language>{language}</dc:language>
    <dc:rights>{copyright_notice}</dc:rights>
    <meta property="dcterms:modified">{modified}</meta>
    <meta property="rendition:layout">pre-paginated</meta>
    <meta property="rendition:spread">none</meta>
  </metadata>
  <manifest>{"".join(manifest)}</manifest>
  <spine page-progression-direction="{page_progression}">{"".join(spine)}</spine>
</package>
""")
