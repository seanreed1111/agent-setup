# Convert a PDF to Markdown with Docling

Follow these steps exactly to save a Markdown copy of a PDF using Docling in Python.

## 1. Add Docling to the project

Check today's date first, then install the latest version:

```bash
date +%F
uv add docling
```

The first run downloads Docling's layout and table models (a few hundred MB). It needs internet access the first time.

## 2. Write the script

Save this as `pdf_to_md.py`:

```python
"""Convert a PDF to Markdown with Docling."""

import sys
from pathlib import Path

from docling.document_converter import DocumentConverter


def pdf_to_markdown(pdf_path: Path, out_path: Path) -> Path:
    """Convert pdf_path to Markdown and write it to out_path."""
    converter = DocumentConverter()
    result = converter.convert(pdf_path)
    markdown = result.document.export_to_markdown()
    out_path.write_text(markdown, encoding="utf-8")
    return out_path


if __name__ == "__main__":
    pdf = Path(sys.argv[1])
    out = Path(sys.argv[2]) if len(sys.argv) > 2 else pdf.with_suffix(".md")
    print(f"Wrote {pdf_to_markdown(pdf, out)}")
```

## 3. Run it

```bash
uv run python pdf_to_md.py path/to/file.pdf
```

Docling prints model-loading progress bars while it runs. That's normal, not an error. A short PDF takes about 10 seconds once the models are downloaded.

The script writes `path/to/file.md` next to the PDF. To write it somewhere else, add a second argument:

```bash
uv run python pdf_to_md.py path/to/file.pdf docs/file.md
```

## 4. Check the result

- Open the `.md` file and confirm it has headings, paragraphs and tables, not one long block of text.
- If the file is empty or has only image placeholders (`<!-- image -->`), the PDF is probably scanned. Tell the user; don't guess at the text.
- Don't edit the PDF. Don't overwrite an existing `.md` file without asking.

## Rules

- Use Docling only. Don't switch to another PDF library without asking.
- Don't change the PDF.
- If the conversion fails, report the full error message. Don't hide it.
