"""Simple heading-based document chunking and TF-IDF retrieval for backend/documents."""
from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

DOCUMENTS_DIR = Path(__file__).resolve().parent / "documents"
SUPPORTED_EXTENSIONS = {".txt", ".md"}

_MD_HEADING_RE = re.compile(r"^\s{0,3}#{1,6}\s+(.+?)\s*$")
_UPPER_HEADING_RE = re.compile(r"^[A-Z0-9][A-Z0-9\s\-/&(),.:]+$")


@dataclass(frozen=True)
class DocumentChunk:
    document: str
    section: str
    text: str


def _looks_like_heading(line: str) -> bool:
    stripped = line.strip()
    if not stripped or len(stripped) > 80:
        return False
    if stripped.endswith((".", "?", "!", ";")):
        return False
    if ":" in stripped:
        return False
    if len(stripped.split()) > 10:
        return False
    return True


def split_document_by_heading(document_name: str, content: str) -> list[DocumentChunk]:
    """Split a plain-text or Markdown document into (document, section, text) chunks."""
    content = content.replace("\r\n", "\n").replace("\r", "\n").strip()
    if not content:
        return []

    lines = content.split("\n")
    has_markdown_headings = any(_MD_HEADING_RE.match(line) for line in lines)

    if has_markdown_headings:
        chunks: list[DocumentChunk] = []
        current_section = "Overview"
        buffer: list[str] = []

        def flush() -> None:
            body = "\n".join(buffer).strip()
            if body:
                chunks.append(DocumentChunk(document=document_name, section=current_section, text=body))

        for line in lines:
            match = _MD_HEADING_RE.match(line)
            if match:
                flush()
                current_section = match.group(1).strip()
                buffer = []
            else:
                buffer.append(line)
        flush()
        return chunks

    # Plain-text format (e.g. star_enterprises_brochure.txt): blank-line separated blocks
    # where the first line of a block is a short section heading followed by body lines.
    blocks = re.split(r"\n\s*\n+", content)
    chunks = []
    pending_heading: str | None = None

    for idx, block in enumerate(blocks):
        block_lines = [line.strip() for line in block.split("\n") if line.strip()]
        if not block_lines:
            continue

        # Skip pure document title + "Source: ..." metadata header block so it does not
        # outrank real sections whenever a user mentions the company name.
        if (
            idx == 0
            and len(block_lines) == 2
            and _UPPER_HEADING_RE.match(block_lines[0])
            and block_lines[1].lower().startswith("source:")
        ):
            continue

        if len(block_lines) == 1:
            single = block_lines[0]
            if _looks_like_heading(single) or _UPPER_HEADING_RE.match(single):
                pending_heading = single
                continue
            section = pending_heading or "Overview"
            pending_heading = None
            chunks.append(DocumentChunk(document=document_name, section=section, text=single))
            continue

        first, rest = block_lines[0], block_lines[1:]
        if _looks_like_heading(first):
            section = first
            body = "\n".join(rest).strip()
            pending_heading = None
        else:
            section = pending_heading or "Overview"
            body = "\n".join(block_lines).strip()
            pending_heading = None

        if body:
            chunks.append(DocumentChunk(document=document_name, section=section, text=body))

    return chunks


def _signature(documents_dir: Path) -> tuple[tuple[str, int, int], ...]:
    if not documents_dir.exists():
        return ()
    entries: list[tuple[str, int, int]] = []
    for path in sorted(documents_dir.iterdir()):
        if path.is_file() and path.suffix.lower() in SUPPORTED_EXTENSIONS:
            stat = path.stat()
            entries.append((path.name, stat.st_mtime_ns, stat.st_size))
    return tuple(entries)


class DocumentRetriever:
    """In-memory TF-IDF retriever over heading-split documents."""

    def __init__(self, documents_dir: Path | str = DOCUMENTS_DIR):
        self.documents_dir = Path(documents_dir)
        self._sig: tuple[tuple[str, int, int], ...] | None = None
        self.chunks: list[DocumentChunk] = []
        self._vectorizer: TfidfVectorizer | None = None
        self._matrix = None

    def _ensure_index(self) -> None:
        current_sig = _signature(self.documents_dir)
        if current_sig == self._sig:
            return

        chunks: list[DocumentChunk] = []
        if self.documents_dir.exists():
            for path in sorted(self.documents_dir.iterdir()):
                if not path.is_file() or path.suffix.lower() not in SUPPORTED_EXTENSIONS:
                    continue
                try:
                    raw = path.read_text(encoding="utf-8-sig")
                except OSError:
                    continue
                chunks.extend(split_document_by_heading(path.name, raw))

        self.chunks = chunks
        self._sig = current_sig

        if not chunks:
            self._vectorizer = None
            self._matrix = None
            return

        corpus = [f"{c.section}\n{c.text}" for c in chunks]
        self._vectorizer = TfidfVectorizer(
            stop_words="english",
            ngram_range=(1, 2),
            sublinear_tf=True,
        )
        self._matrix = self._vectorizer.fit_transform(corpus)

    def retrieve(self, query: str, top_k: int = 3, min_score: float = 0.05) -> list[dict]:
        self._ensure_index()
        cleaned = (query or "").strip()
        if not cleaned or not self.chunks or self._vectorizer is None or self._matrix is None:
            return []

        query_vec = self._vectorizer.transform([cleaned])
        scores = cosine_similarity(query_vec, self._matrix).ravel()
        ranked = sorted(enumerate(scores), key=lambda item: float(item[1]), reverse=True)

        results: list[dict] = []
        for idx, score in ranked[: max(1, top_k)]:
            if float(score) < min_score:
                continue
            chunk = self.chunks[idx]
            results.append(
                {
                    "document": chunk.document,
                    "section": chunk.section,
                    "text": chunk.text,
                    "score": round(float(score), 4),
                }
            )
        return results


_DEFAULT_RETRIEVER = DocumentRetriever(DOCUMENTS_DIR)


def retrieve_documents(
    query: str,
    *,
    top_k: int = 3,
    min_score: float = 0.05,
    documents_dir: Path | str | None = None,
) -> list[dict]:
    if documents_dir is not None:
        return DocumentRetriever(documents_dir).retrieve(query, top_k=top_k, min_score=min_score)
    return _DEFAULT_RETRIEVER.retrieve(query, top_k=top_k, min_score=min_score)


def format_documents_for_prompt(chunks: Iterable[dict]) -> str:
    """Format retrieved chunks as clearly delimited untrusted reference text."""
    chunk_list = list(chunks)
    if not chunk_list:
        return "No relevant document sections were found."

    parts: list[str] = []
    for item in chunk_list:
        safe_doc = str(item["document"]).replace("</documents>", "[/documents]")
        safe_sec = str(item["section"]).replace("</documents>", "[/documents]")
        safe_txt = str(item["text"]).replace("</documents>", "[/documents]").replace("<documents>", "[documents]")
        parts.append(f"[Document: {safe_doc} | Section: {safe_sec}]\n{safe_txt}")
    return "\n\n".join(parts)
