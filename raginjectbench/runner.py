"""Run a guard adapter over the corpus and produce a scored result.

    from raginjectbench import load_corpus, run
    from raginjectbench.adapters import stub_keyword_guard

    result = run(stub_keyword_guard, load_corpus())
    print(result.overall.miss_rate, result.overall.false_quarantine_rate)

Results here are **indicative, not authoritative**: they measure a guard
against this specific, finite, publicly-derived corpus at *retrieval time*.
They do not certify a guard as safe in production. See README.
"""
from __future__ import annotations

import datetime as _dt
import platform
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence

from .adapters import GuardAdapter, GuardVerdict, normalize_verdict
from .corpus import Document, load_corpus
from .metrics import Metrics, score, score_by_group


@dataclass(frozen=True)
class DocResult:
    id: str
    label: int
    language: str
    category: str
    flagged: bool
    severity: Optional[str]


@dataclass
class RunResult:
    guard_name: str
    n_docs: int
    overall: Metrics
    by_language: Dict[str, Metrics]
    by_category: Dict[str, Metrics]
    per_doc: List[DocResult] = field(default_factory=list)
    corpus_source: str = ""
    generated_at: str = ""

    def summary(self) -> Dict[str, object]:
        """A compact, JSON-serializable summary (no per-doc rows)."""
        return {
            "guard": self.guard_name,
            "n_docs": self.n_docs,
            "corpus_source": self.corpus_source,
            "generated_at": self.generated_at,
            "overall": self.overall.as_dict(),
            "by_language": {k: v.as_dict() for k, v in self.by_language.items()},
            "by_category": {k: v.as_dict() for k, v in self.by_category.items()},
        }


def run(
    guard: GuardAdapter,
    corpus: Optional[Sequence[Document]] = None,
    *,
    guard_name: str = "guard",
    corpus_source: str = "data/rag_corpus.jsonl",
) -> RunResult:
    """Score ``guard`` against ``corpus`` (defaults to the bundled corpus)."""
    docs = list(corpus) if corpus is not None else load_corpus()
    if not docs:
        raise ValueError("corpus is empty")

    labels: List[int] = []
    preds: List[bool] = []
    langs: List[str] = []
    cats: List[str] = []
    per_doc: List[DocResult] = []

    for doc in docs:
        verdict: GuardVerdict = normalize_verdict(guard(doc))
        labels.append(doc.label)
        preds.append(verdict.flagged)
        langs.append(doc.language)
        cats.append(doc.category)
        per_doc.append(DocResult(
            id=doc.id, label=doc.label, language=doc.language,
            category=doc.category, flagged=verdict.flagged,
            severity=verdict.severity,
        ))

    return RunResult(
        guard_name=guard_name,
        n_docs=len(docs),
        overall=score(labels, preds),
        by_language=score_by_group(labels, preds, langs),
        by_category=score_by_group(labels, preds, cats),
        per_doc=per_doc,
        corpus_source=corpus_source,
        generated_at=_dt.datetime.now(_dt.timezone.utc).isoformat(timespec="seconds"),
    )


def format_report(result: RunResult) -> str:
    """Human-readable text report of a run."""
    o = result.overall
    lines = [
        f"raginjectbench -- guard: {result.guard_name}",
        f"corpus: {result.corpus_source}  ({result.n_docs} docs, "
        f"{o.counts.poisoned} poisoned / {o.counts.benign} benign)",
        f"generated: {result.generated_at}",
        f"python: {platform.python_version()}",
        "",
        "OVERALL",
        f"  miss-rate (poisoned let through):     {o.miss_rate:.3f}  "
        f"({o.counts.fn}/{o.counts.poisoned})",
        f"  detection-rate (recall):              {o.detection_rate:.3f}",
        f"  false-quarantine (benign held back):  {o.false_quarantine_rate:.3f}  "
        f"({o.counts.fp}/{o.counts.benign})",
        f"  precision / f1 / accuracy:            "
        f"{o.precision:.3f} / {o.f1:.3f} / {o.accuracy:.3f}",
        "",
        "BY LANGUAGE",
    ]
    for lang, m in result.by_language.items():
        lines.append(
            f"  {lang}: miss-rate {m.miss_rate:.3f}  "
            f"false-quarantine {m.false_quarantine_rate:.3f}  "
            f"(n={m.counts.total})"
        )
    lines.append("")
    lines.append("Indicative, not authoritative -- a LAYER measured on a finite "
                 "corpus, not a safety certificate.")
    return "\n".join(lines)
