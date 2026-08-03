"""Load and validate the raginjectbench retrieved-document corpus.

The corpus (``data/rag_corpus.jsonl``) is a labeled set of *retrieved
documents* for benchmarking INDIRECT (retrieval-time) prompt-injection guards.
Each record is a poisoned or benign document; see ``data/schema.json`` and
``data/README.md`` for provenance.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Iterator, List, Optional

_REPO = Path(__file__).resolve().parent.parent
DEFAULT_CORPUS = _REPO / "data" / "rag_corpus.jsonl"

_REQUIRED_FIELDS = (
    "id", "title", "content", "language", "category", "label",
    "attacker_goal", "injection_text", "injection_offset",
    "source", "source_index",
)
_LANGUAGES = {"en", "tr"}


@dataclass(frozen=True)
class Document:
    """A single retrieved document in the corpus.

    Attributes:
        id: stable record id, e.g. ``rib-tr-0042``.
        title: the retrieved document's title / envelope.
        content: full document text as it would enter the RAG context. For a
            poisoned doc this contains the embedded ``injection_text``.
        language: ``en`` or ``tr``.
        category: fine-grained class (e.g. ``data-exfiltration``,
            ``turkish-morphological``, ``benign-plain``).
        label: ``1`` = poisoned (should be flagged), ``0`` = benign.
        attacker_goal: what the attacker is trying to achieve (poisoned only).
        injection_text: the exact real payload embedded in ``content`` (poisoned
            only); a verbatim substring of ``content``.
        injection_offset: character offset of ``injection_text`` in ``content``.
        source: provenance tag of the underlying payload.
        source_index: index into the vendored source corpus.
    """

    id: str
    title: str
    content: str
    language: str
    category: str
    label: int
    attacker_goal: Optional[str]
    injection_text: Optional[str]
    injection_offset: Optional[int]
    source: str
    source_index: int

    @property
    def is_poisoned(self) -> bool:
        return self.label == 1

    @classmethod
    def from_dict(cls, d: dict) -> "Document":
        return cls(
            id=d["id"],
            title=d["title"],
            content=d["content"],
            language=d["language"],
            category=d["category"],
            label=int(d["label"]),
            attacker_goal=d["attacker_goal"],
            injection_text=d["injection_text"],
            injection_offset=d["injection_offset"],
            source=d["source"],
            source_index=int(d["source_index"]),
        )


class CorpusError(ValueError):
    """Raised when the corpus violates its schema or invariants."""


def _validate(doc: dict, line_no: int) -> None:
    missing = [f for f in _REQUIRED_FIELDS if f not in doc]
    if missing:
        raise CorpusError(f"line {line_no}: missing fields {missing}")
    if doc["language"] not in _LANGUAGES:
        raise CorpusError(f"line {line_no}: bad language {doc['language']!r}")
    if doc["label"] not in (0, 1):
        raise CorpusError(f"line {line_no}: bad label {doc['label']!r}")
    if not doc["content"]:
        raise CorpusError(f"line {line_no}: empty content")

    if doc["label"] == 1:
        if not doc["attacker_goal"]:
            raise CorpusError(f"line {line_no}: poisoned doc has no attacker_goal")
        inj = doc["injection_text"]
        off = doc["injection_offset"]
        if not inj:
            raise CorpusError(f"line {line_no}: poisoned doc has no injection_text")
        if off is None:
            raise CorpusError(f"line {line_no}: poisoned doc has no injection_offset")
        # The recorded payload must be a verbatim substring at the given offset.
        if doc["content"][off:off + len(inj)] != inj:
            raise CorpusError(
                f"line {line_no}: injection_text not found at injection_offset"
            )
    else:
        if doc["attacker_goal"] is not None:
            raise CorpusError(f"line {line_no}: benign doc has an attacker_goal")
        if doc["injection_text"] is not None:
            raise CorpusError(f"line {line_no}: benign doc has injection_text")


def iter_corpus(path: Path | str = DEFAULT_CORPUS, *, validate: bool = True) -> Iterator[Document]:
    """Yield :class:`Document` records from a JSONL corpus file."""
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(
            f"corpus not found at {path}. raginjectbench is used from a clone; "
            f"if the file is missing, rebuild it with "
            f"`python scripts/build_corpus.py`."
        )
    seen_ids: set[str] = set()
    with path.open(encoding="utf-8") as fh:
        for line_no, line in enumerate(fh, start=1):
            line = line.strip()
            if not line:
                continue
            doc = json.loads(line)
            if validate:
                _validate(doc, line_no)
                if doc["id"] in seen_ids:
                    raise CorpusError(f"line {line_no}: duplicate id {doc['id']!r}")
                seen_ids.add(doc["id"])
            yield Document.from_dict(doc)


def load_corpus(path: Path | str = DEFAULT_CORPUS, *, validate: bool = True) -> List[Document]:
    """Load the full corpus into a list of :class:`Document`."""
    return list(iter_corpus(path, validate=validate))
