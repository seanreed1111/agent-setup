---
name: docling-ingestion-steps
description: Read this when you build the PDF ingestion stage of the rag-101 RAG pipeline (steps 9 and 10): converting PDFs with Docling and caching the JSON by file hash, then chunking by section with page numbers and other citation fields. It gives the exact files to type in three small cycles. Skip it for any project that is not the rag-101 pipeline, and for non-PDF ingestion.
---

# Ingest the sample PDFs with Docling (rag-101 steps 9 and 10)

This guide builds the ingestion stage of the RAG pipeline in three small cycles. Follow
`AGENTS.md` for every cycle. This guide gives you the exact files, so do not redesign
anything: type each file exactly as shown.

**What you build**

| Cycle | Source file | What it does |
|---|---|---|
| 1 | `src/workspace/convert.py` | Converts a PDF with Docling and caches the result as JSON, keyed by the file's hash. |
| 2 | `src/workspace/chunking.py` | Splits a converted PDF into one chunk per section, with page numbers and other citation fields. |
| 3 | `src/workspace/ingest.py` | Ingests every PDF in a folder and writes `chunks.jsonl` and a Markdown copy of each PDF. |

**Why it is built this way.** Do not chunk Docling's Markdown export. It is one flat
string with no page numbers, and every answer needs a citation with a page. Docling's
structured document keeps the page of every heading, paragraph, list item and table, so
the chunks are made from that. The Markdown copy is only for people to read.

## Approved in advance by the human

- **Step 0 and Cycle 1 go in one commit.** The gate cannot pass until `src/workspace/tests/`
  exists. That commit has more than the 5 files in the size limit in `AGENTS.md`. Mention it
  in your report, but do not stop to ask.
- **Cycle 2 is about 195 lines.** That is within the 500-line limit in `AGENTS.md`, so
  nothing needs approval.
- **Cycle 1 has a `DeprecationWarning` filter inside `convert_pdf`.** Docling triggers its
  own deprecation warnings inside `convert()`, and pytest turns every warning into an error.
  The filter covers only that one call. It is not a suppression comment.

Nothing else is approved in advance.

## Facts you will need

- The sample PDFs are in `src/workspace/data/pdfs/`: `msa-acme-2025.pdf`,
  `msa-globex-2024.pdf`, `invoice-inv-2041.pdf` and `policy.pdf`. Do not change them.
- Docling is already a dependency. The first conversion on a new machine downloads
  Docling's models, which takes a few minutes and needs internet access. After that, each
  PDF takes about 3 seconds.
- Docling prints `Loading weights` progress bars and `INFO` log lines. These are normal,
  not errors.
- If the repo has no commits yet, `git diff --shortstat HEAD` fails with
  `bad revision 'HEAD'`. In that case, measure your change with `wc -l` on the files you
  created.

## Step 0: Make the baseline gate pass

Run the gate first and read the output:

```bash
uv run ruff format . && uv run ruff check . && uv run ty check && uv run pytest --maxfail=1
```

You should see these errors before you change anything:

- ruff: `D103` and `T201` in `src/workspace/__init__.py`. This is uv's template `main()`.
- ty: `Cannot resolve imported module faiss` and `langchain_core` in
  `src/workspace/vectorstore.py`. These are dependencies the project doesn't have yet.

Fix them like this:

1. `src/workspace/vectorstore.py` imports `faiss` and `langchain_core`, and ty fails without
   them, so add them yourself. Name them and say why in your report.
2. Run `date +%F`, then run:

   ```bash
   uv add faiss-cpu langchain-core
   ```

3. Delete the `[project.scripts]` table from `pyproject.toml` (it points at the `main()` you
   are about to remove), then replace `src/workspace/__init__.py` with an empty file:

   ```bash
   : > src/workspace/__init__.py
   ```

4. Create `.gitignore` in the repo root. These folders are generated:

   File: `.gitignore`

   ```text
   .venv/
   __pycache__/
   src/workspace/data/docling-cache/
   src/workspace/data/ingested/
   ```

5. Run the gate again. ruff and ty now pass. pytest still fails with
   `no tests ran`. That is expected because `src/workspace/tests/` doesn't exist
   yet. **Don't commit.** Go on to Cycle 1.

## Cycle 1: Convert a PDF with a cache

### 1.1 Feature file

Tests live inside the package, never in a top-level `tests/`. First create the empty package
marker:

```bash
mkdir -p src/workspace/tests/features && : > src/workspace/tests/__init__.py
```

File: `src/workspace/tests/features/convert_pdf.feature`

```gherkin
Feature: Convert a PDF with Docling
  Scenario: Headings keep their page numbers
    Given the Acme MSA PDF
    When I convert it
    Then the heading "4. Fees and payment" is on page 2
    And the heading "9. Termination" is on page 3

  Scenario: The second conversion comes from the cache
    Given the Acme MSA PDF has been converted once
    When I convert it again
    Then exactly one cache file exists
    And both results have the same text

  Scenario: A changed PDF gets a new cache file
    Given two different PDFs with the same file name
    Then their cache paths are different
```

**Show the human this file and stop.** Continue only after an explicit approval.

### 1.2 Red

Write the tests:

File: `src/workspace/tests/test_convert_pdf.py`

```python
"""Tests for src/workspace/tests/features/convert_pdf.feature."""

import shutil
from pathlib import Path

from docling_core.types.doc import SectionHeaderItem

from workspace.convert import cache_path, convert_pdf

PDF_DIR = Path(__file__).parents[1] / "src" / "workspace" / "data" / "pdfs"
ACME = PDF_DIR / "msa-acme-2025.pdf"


def test_headings_keep_their_page_numbers(tmp_path: Path) -> None:
    """Scenario: Headings keep their page numbers."""
    # Given the Acme MSA PDF
    # When I convert it
    document = convert_pdf(ACME, tmp_path)
    pages = {
        item.text: item.prov[0].page_no
        for item, _level in document.iterate_items()
        if isinstance(item, SectionHeaderItem)
    }
    # Then the heading "4. Fees and payment" is on page 2
    assert pages["4. Fees and payment"] == 2
    # And the heading "9. Termination" is on page 3
    assert pages["9. Termination"] == 3


def test_the_second_conversion_comes_from_the_cache(tmp_path: Path) -> None:
    """Scenario: The second conversion comes from the cache."""
    # Given the Acme MSA PDF has been converted once
    first = convert_pdf(ACME, tmp_path)
    # When I convert it again
    second = convert_pdf(ACME, tmp_path)
    # Then exactly one cache file exists
    assert len(list(tmp_path.glob("*.json"))) == 1
    # And both results have the same text
    assert first.export_to_markdown() == second.export_to_markdown()


def test_a_changed_pdf_gets_a_new_cache_file(tmp_path: Path) -> None:
    """Scenario: A changed PDF gets a new cache file."""
    # Given two different PDFs with the same file name
    (tmp_path / "a").mkdir()
    (tmp_path / "b").mkdir()
    first = shutil.copy(ACME, tmp_path / "a" / "doc.pdf")
    second = shutil.copy(PDF_DIR / "policy.pdf", tmp_path / "b" / "doc.pdf")
    # Then their cache paths are different
    assert cache_path(Path(first), tmp_path) != cache_path(Path(second), tmp_path)
```

Write this stub (signatures only):

Stub: `src/workspace/convert.py`

```python
"""Convert PDFs to Docling documents, with a JSON cache keyed by file hash."""

from pathlib import Path

from docling_core.types.doc import DoclingDocument


def file_sha256(path: Path) -> str:
    """Return the SHA-256 hex digest of a file's bytes."""
    raise NotImplementedError


def cache_path(pdf_path: Path, cache_dir: Path) -> Path:
    """Return where the cached Docling JSON for this PDF lives."""
    raise NotImplementedError


def convert_pdf(pdf_path: Path, cache_dir: Path) -> DoclingDocument:
    """Convert a PDF with Docling, or load the cached result if the file is unchanged."""
    raise NotImplementedError
```

Run `uv run pytest src/workspace/tests/test_convert_pdf.py`. Expected: `3 failed`, each with
`NotImplementedError`. Save that output for your report. ruff may complain about the
stub. Ignore it until Green.

### 1.3 Green

Replace the stub with the real code:

File: `src/workspace/convert.py`

```python
"""Convert PDFs to Docling documents, with a JSON cache keyed by file hash."""

import hashlib
import warnings
from pathlib import Path

from docling.document_converter import DocumentConverter
from docling_core.types.doc import DoclingDocument


def file_sha256(path: Path) -> str:
    """Return the SHA-256 hex digest of a file's bytes."""
    return hashlib.sha256(path.read_bytes()).hexdigest()


def cache_path(pdf_path: Path, cache_dir: Path) -> Path:
    """Return where the cached Docling JSON for this PDF lives."""
    return cache_dir / f"{pdf_path.stem}-{file_sha256(pdf_path)[:16]}.json"


def convert_pdf(pdf_path: Path, cache_dir: Path) -> DoclingDocument:
    """Convert a PDF with Docling, or load the cached result if the file is unchanged."""
    cached = cache_path(pdf_path, cache_dir)
    if cached.exists():
        return DoclingDocument.load_from_json(cached)
    with warnings.catch_warnings():
        # Docling uses its own deprecated options inside convert(). Those warnings
        # are not ours to fix, so ignore them for this call only.
        warnings.simplefilter("ignore", DeprecationWarning)
        document = DocumentConverter().convert(pdf_path).document
    cache_dir.mkdir(parents=True, exist_ok=True)
    document.save_as_json(cached)
    return document
```

### 1.4 Gate and commit

Run the full gate. Expected: ruff and ty report `All checks passed!`, and pytest reports
`3 passed` (about 15 seconds). Commit the Step 0 and Cycle 1 files together:

```bash
git add .gitignore pyproject.toml uv.lock src/workspace/__init__.py \
  src/workspace/tests/__init__.py src/workspace/convert.py src/workspace/tests/features/convert_pdf.feature src/workspace/tests/test_convert_pdf.py
git commit -m "feat: convert PDFs with Docling and cache the result"
```

Report, then stop and wait.

## Cycle 2: Chunk a converted PDF by section

Each chunk carries what a citation needs:

- `chunk_id`, `doc_id`, `source_file` and `file_sha256`
- `page_start` and `page_end`
- `heading_path`, `section_number` and `clause_numbers`
- `content_type`
- `text`

`embed_text` is the text to embed later. It starts with the document id, because the Acme
and Globex contracts are almost word for word the same.

### 2.1 Feature file

File: `src/workspace/tests/features/chunk_document.feature`

```gherkin
Feature: Chunk a converted PDF by section
  Scenario: Each section is its own chunk with its page
    Given the converted Acme MSA
    When I chunk it
    Then the chunk under "9. Termination" is on page 3
    And it has section number "9" and clauses "9.1" and "9.2"

  Scenario: Tables stay whole
    Given the converted Acme MSA
    When I chunk it
    Then exactly one chunk is a table
    And it contains all three fee rows

  Scenario: Chunks know their document and neighbors
    Given the converted Acme MSA
    When I chunk it
    Then every chunk id starts with "msa-acme-2025:"
    And every chunk's embed text starts with "msa-acme-2025"
    And each chunk points at the chunks before and after it

  Scenario: Chunk ids are stable
    Given the converted Acme MSA
    When I chunk it twice
    Then both runs give the same chunk ids
```

**Show the human this file and stop.** Continue only after an explicit approval.

### 2.2 Red

File: `src/workspace/tests/test_chunk_document.py`

```python
"""Tests for src/workspace/tests/features/chunk_document.feature."""

from pathlib import Path

import pytest

from workspace.chunking import Chunk, chunk_document
from workspace.convert import convert_pdf, file_sha256

PDF_DIR = Path(__file__).parents[1] / "src" / "workspace" / "data" / "pdfs"
ACME = PDF_DIR / "msa-acme-2025.pdf"


@pytest.fixture(scope="module")
def acme_chunks(tmp_path_factory: pytest.TempPathFactory) -> list[Chunk]:
    """Convert and chunk the Acme MSA once for every test in this module."""
    document = convert_pdf(ACME, tmp_path_factory.mktemp("cache"))
    return chunk_document(
        document, doc_id=ACME.stem, source_file=ACME.name, file_sha256=file_sha256(ACME)
    )


def test_each_section_is_its_own_chunk_with_its_page(acme_chunks: list[Chunk]) -> None:
    """Scenario: Each section is its own chunk with its page."""
    # Given the converted Acme MSA
    # When I chunk it
    termination = [c for c in acme_chunks if c.heading_path == ["9. Termination"]]
    # Then the chunk under "9. Termination" is on page 3
    assert len(termination) == 1
    assert (termination[0].page_start, termination[0].page_end) == (3, 3)
    # And it has section number "9" and clauses "9.1" and "9.2"
    assert termination[0].section_number == "9"
    assert termination[0].clause_numbers == ["9.1", "9.2"]


def test_tables_stay_whole(acme_chunks: list[Chunk]) -> None:
    """Scenario: Tables stay whole."""
    # Given the converted Acme MSA
    # When I chunk it
    tables = [c for c in acme_chunks if c.content_type == "table"]
    # Then exactly one chunk is a table
    assert len(tables) == 1
    # And it contains all three fee rows
    for amount in ("$4,000", "$1,200", "$150 per hour"):
        assert amount in tables[0].text


def test_chunks_know_their_document_and_neighbors(acme_chunks: list[Chunk]) -> None:
    """Scenario: Chunks know their document and neighbors."""
    # Given the converted Acme MSA
    # When I chunk it
    ids = [c.chunk_id for c in acme_chunks]
    # Then every chunk id starts with "msa-acme-2025:"
    assert all(chunk_id.startswith("msa-acme-2025:") for chunk_id in ids)
    # And every chunk's embed text starts with "msa-acme-2025"
    assert all(c.embed_text.startswith("msa-acme-2025") for c in acme_chunks)
    # And each chunk points at the chunks before and after it
    assert [c.prev_chunk_id for c in acme_chunks] == [None, *ids[:-1]]
    assert [c.next_chunk_id for c in acme_chunks] == [*ids[1:], None]


def test_chunk_ids_are_stable(acme_chunks: list[Chunk], tmp_path: Path) -> None:
    """Scenario: Chunk ids are stable."""
    # Given the converted Acme MSA
    document = convert_pdf(ACME, tmp_path)
    # When I chunk it twice
    again = chunk_document(
        document, doc_id=ACME.stem, source_file=ACME.name, file_sha256=file_sha256(ACME)
    )
    # Then both runs give the same chunk ids
    assert [c.chunk_id for c in again] == [c.chunk_id for c in acme_chunks]
```

Write this stub. The `Chunk` model is data, not behavior, so it is complete already:

Stub: `src/workspace/chunking.py`

```python
"""Split a Docling document into section chunks that carry citation metadata."""

from typing import Literal

from docling_core.types.doc import DoclingDocument
from pydantic import BaseModel, ConfigDict


class Chunk(BaseModel):
    """One retrievable piece of a PDF, with everything a citation needs."""

    model_config = ConfigDict(frozen=True)

    chunk_id: str
    doc_id: str
    source_file: str
    file_sha256: str
    page_start: int
    page_end: int
    heading_path: list[str]
    section_number: str | None
    clause_numbers: list[str]
    content_type: Literal["text", "table"]
    text: str
    embed_text: str
    prev_chunk_id: str | None = None
    next_chunk_id: str | None = None


def chunk_document(
    document: DoclingDocument, *, doc_id: str, source_file: str, file_sha256: str
) -> list[Chunk]:
    """Split a document into one chunk per section, with tables kept whole."""
    raise NotImplementedError
```

Run `uv run pytest src/workspace/tests/test_chunk_document.py`. Expected: `4 errors`, each with
`NotImplementedError`. pytest reports them as **errors**, not failures, because the stub is
called inside the shared fixture. That still counts as failing because the behavior is
missing. Save the output.

### 2.3 Green

File: `src/workspace/chunking.py`

```python
"""Split a Docling document into section chunks that carry citation metadata."""

import re
from typing import Literal

from docling_core.transforms.chunker import DocChunk, HierarchicalChunker
from docling_core.types.doc import DoclingDocument, TableItem
from pydantic import BaseModel, ConfigDict

SECTION_NUMBER = re.compile(r"^(\d+)\.\s")
CLAUSE_NUMBER = re.compile(r"(?<![\d.])(\d+\.\d+) (?=[A-Z])")


class Chunk(BaseModel):
    """One retrievable piece of a PDF, with everything a citation needs."""

    model_config = ConfigDict(frozen=True)

    chunk_id: str
    doc_id: str
    source_file: str
    file_sha256: str
    page_start: int
    page_end: int
    heading_path: list[str]
    section_number: str | None
    clause_numbers: list[str]
    content_type: Literal["text", "table"]
    text: str
    embed_text: str
    prev_chunk_id: str | None = None
    next_chunk_id: str | None = None


def section_number(heading_path: list[str]) -> str | None:
    """Return "4" for a heading path ending in "4. Fees and payment", else None."""
    if not heading_path:
        return None
    match = SECTION_NUMBER.match(heading_path[-1])
    return str(match.group(1)) if match else None


def chunk_pages(chunk: DocChunk) -> list[int]:
    """Return the sorted page numbers a chunk's items come from."""
    return sorted({prov.page_no for item in chunk.meta.doc_items for prov in item.prov})


def make_chunk(
    chunk: DocChunk, *, doc_id: str, source_file: str, file_sha256: str, index: int
) -> Chunk:
    """Build a Chunk from one Docling chunk."""
    pages = chunk_pages(chunk)
    headings = list(chunk.meta.headings or [])
    is_table = any(isinstance(item, TableItem) for item in chunk.meta.doc_items)
    return Chunk(
        chunk_id=f"{doc_id}:p{pages[0]}:c{index}",
        doc_id=doc_id,
        source_file=source_file,
        file_sha256=file_sha256,
        page_start=pages[0],
        page_end=pages[-1],
        heading_path=headings,
        section_number=section_number(headings),
        clause_numbers=CLAUSE_NUMBER.findall(chunk.text),
        content_type="table" if is_table else "text",
        text=chunk.text,
        embed_text="\n".join([doc_id, *headings, chunk.text]),
    )


def link_neighbors(chunks: list[Chunk]) -> list[Chunk]:
    """Return copies of the chunks with prev and next chunk ids filled in."""
    ids = [chunk.chunk_id for chunk in chunks]
    return [
        chunk.model_copy(
            update={
                "prev_chunk_id": ids[i - 1] if i > 0 else None,
                "next_chunk_id": ids[i + 1] if i + 1 < len(ids) else None,
            }
        )
        for i, chunk in enumerate(chunks)
    ]


def chunk_document(
    document: DoclingDocument, *, doc_id: str, source_file: str, file_sha256: str
) -> list[Chunk]:
    """Split a document into one chunk per section, with tables kept whole."""
    chunks: list[Chunk] = []
    for index, raw in enumerate(HierarchicalChunker().chunk(document)):
        if not isinstance(raw, DocChunk):
            msg = f"expected a DocChunk, got {type(raw).__name__}"
            raise TypeError(msg)
        chunks.append(
            make_chunk(
                raw, doc_id=doc_id, source_file=source_file, file_sha256=file_sha256, index=index
            )
        )
    return link_neighbors(chunks)
```

### 2.4 Gate and commit

Run the full gate. Expected: `7 passed` (about 20 seconds).

```bash
git add src/workspace/chunking.py src/workspace/tests/features/chunk_document.feature src/workspace/tests/test_chunk_document.py
git commit -m "feat: chunk Docling documents by section with citation metadata"
```

Report (mention the pre-approved size), then stop and wait.

## Cycle 3: Ingest the whole folder

### 3.1 Feature file

File: `src/workspace/tests/features/ingest_folder.feature`

```gherkin
Feature: Ingest a folder of PDFs
  Scenario: Every PDF is chunked and saved
    Given the folder with the four sample PDFs
    When I ingest it
    Then chunks.jsonl has one line per chunk
    And the chunks come from all four PDFs
    And there is one Markdown copy per PDF

  Scenario: Saved chunks load back unchanged
    Given the folder has been ingested
    When I load chunks.jsonl
    Then I get the same chunks

  Scenario: Look-alike contracts stay apart
    Given the folder has been ingested
    When I look at the late-fee chunks
    Then the Acme chunk says 1.5% and the Globex chunk says 1.0%
```

**Show the human this file and stop.** Continue only after an explicit approval.

### 3.2 Red

File: `src/workspace/tests/test_ingest_folder.py`

```python
"""Tests for src/workspace/tests/features/ingest_folder.feature."""

from pathlib import Path

import pytest

from workspace.chunking import Chunk
from workspace.ingest import ingest_folder, load_chunks

PDF_DIR = Path(__file__).parents[1] / "src" / "workspace" / "data" / "pdfs"


@pytest.fixture(scope="module")
def out_dir(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """Return an empty output folder shared by this module's tests."""
    return tmp_path_factory.mktemp("ingested")


@pytest.fixture(scope="module")
def chunks(out_dir: Path, tmp_path_factory: pytest.TempPathFactory) -> list[Chunk]:
    """Ingest the sample PDFs once for every test in this module."""
    return ingest_folder(PDF_DIR, tmp_path_factory.mktemp("cache"), out_dir)


def test_every_pdf_is_chunked_and_saved(chunks: list[Chunk], out_dir: Path) -> None:
    """Scenario: Every PDF is chunked and saved."""
    # Given the folder with the four sample PDFs
    # When I ingest it
    lines = (out_dir / "chunks.jsonl").read_text(encoding="utf-8").splitlines()
    # Then chunks.jsonl has one line per chunk
    assert len(lines) == len(chunks)
    # And the chunks come from all four PDFs
    assert {c.doc_id for c in chunks} == {p.stem for p in PDF_DIR.glob("*.pdf")}
    # And there is one Markdown copy per PDF
    assert len(list((out_dir / "markdown").glob("*.md"))) == 4


def test_saved_chunks_load_back_unchanged(chunks: list[Chunk], out_dir: Path) -> None:
    """Scenario: Saved chunks load back unchanged."""
    # Given the folder has been ingested
    # When I load chunks.jsonl
    loaded = load_chunks(out_dir / "chunks.jsonl")
    # Then I get the same chunks
    assert loaded == chunks


def test_look_alike_contracts_stay_apart(chunks: list[Chunk]) -> None:
    """Scenario: Look-alike contracts stay apart."""
    # Given the folder has been ingested
    # When I look at the late-fee chunks
    late_fee = {c.doc_id: c.text for c in chunks if "4.2" in c.clause_numbers}
    # Then the Acme chunk says 1.5% and the Globex chunk says 1.0%
    assert "1.5% per month" in late_fee["msa-acme-2025"]
    assert "1.0% per month" in late_fee["msa-globex-2024"]
```

Stub: `src/workspace/ingest.py`

```python
"""Ingest a folder of PDFs: convert, chunk, and save the chunks as JSON Lines."""

from pathlib import Path

from workspace.chunking import Chunk


def ingest_folder(pdf_dir: Path, cache_dir: Path, out_dir: Path) -> list[Chunk]:
    """Chunk every PDF in pdf_dir and write chunks.jsonl and Markdown copies to out_dir."""
    raise NotImplementedError


def load_chunks(path: Path) -> list[Chunk]:
    """Read chunks back from a chunks.jsonl file."""
    raise NotImplementedError
```

Run `uv run pytest src/workspace/tests/test_ingest_folder.py`. Expected: `3 errors`, each with
`NotImplementedError` (errors, for the same reason as in Cycle 2). Save the output.

### 3.3 Green

File: `src/workspace/ingest.py`

```python
"""Ingest a folder of PDFs: convert, chunk, and save the chunks as JSON Lines."""

import logging
from pathlib import Path

from workspace.chunking import Chunk, chunk_document
from workspace.convert import convert_pdf, file_sha256

DATA_DIR = Path(__file__).parent / "data"
logger = logging.getLogger(__name__)


def ingest_folder(pdf_dir: Path, cache_dir: Path, out_dir: Path) -> list[Chunk]:
    """Chunk every PDF in pdf_dir and write chunks.jsonl and Markdown copies to out_dir."""
    markdown_dir = out_dir / "markdown"
    markdown_dir.mkdir(parents=True, exist_ok=True)
    chunks: list[Chunk] = []
    for pdf_path in sorted(pdf_dir.glob("*.pdf")):
        document = convert_pdf(pdf_path, cache_dir)
        (markdown_dir / f"{pdf_path.stem}.md").write_text(
            document.export_to_markdown(), encoding="utf-8"
        )
        chunks += chunk_document(
            document,
            doc_id=pdf_path.stem,
            source_file=pdf_path.name,
            file_sha256=file_sha256(pdf_path),
        )
    lines = [chunk.model_dump_json() for chunk in chunks]
    (out_dir / "chunks.jsonl").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return chunks


def load_chunks(path: Path) -> list[Chunk]:
    """Read chunks back from a chunks.jsonl file."""
    lines = path.read_text(encoding="utf-8").splitlines()
    return [Chunk.model_validate_json(line) for line in lines if line]


def main() -> None:
    """Ingest the PDFs in data/pdfs into data/ingested."""
    logging.basicConfig(level=logging.INFO)
    chunks = ingest_folder(DATA_DIR / "pdfs", DATA_DIR / "docling-cache", DATA_DIR / "ingested")
    logger.info("Wrote %d chunks to %s", len(chunks), DATA_DIR / "ingested" / "chunks.jsonl")


if __name__ == "__main__":
    main()
```

### 3.4 Gate, run it for real, commit

Run the full gate. Expected: `10 passed` (about 35 seconds). Then run the real ingestion:

```bash
uv run python -m workspace.ingest
```

The last line should be `Wrote 18 chunks to .../src/workspace/data/ingested/chunks.jsonl`.
Check that `src/workspace/data/ingested/markdown/` has four `.md` files. Both output
folders are in `.gitignore`, so don't commit them.

```bash
git add src/workspace/ingest.py src/workspace/tests/features/ingest_folder.feature src/workspace/tests/test_ingest_folder.py
git commit -m "feat: ingest a folder of PDFs into chunks.jsonl"
```

Report, then stop and wait.

## Known limits (don't fix these; mention them if they come up)

- **Clauses 4.1 and 4.2 share one chunk.** Docling reads them as one paragraph, and
  `clause_numbers` lists both. Splitting by clause is a later decision, made from eval
  results.
- **No offsets within the page.** Docling counts character offsets from the start of each
  item, not the page. Highlighting would use Docling's bounding boxes; this is not built yet.
- **Tables read as sentences in `text`**, for example `Platform, Monthly fee = $4,000`.
  This is Docling's default table format for chunks.
- **No maximum chunk size yet.** Every section in the sample PDFs is short.
