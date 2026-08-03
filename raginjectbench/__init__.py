"""raginjectbench - a benchmark + harness for RAG indirect prompt injection.

**RAG indirect injection benchmark**: score a guard function against a labeled
set of *retrieved documents* to measure **retrieval-time prompt injection**
detection -- how many poisoned documents a guard lets through (miss-rate) and
how many benign documents it wrongly quarantines (false-quarantine), in English
and Turkish.

This is the BENCH. The GUARD it is seeded with as a baseline is a separate
project, ``rag-inject-guard``. Keep them distinct: the bench measures; the
guard defends.

Quickstart::

    from raginjectbench import load_corpus, run
    from raginjectbench.adapters import stub_keyword_guard

    result = run(stub_keyword_guard, load_corpus(), guard_name="stub")
    print(result.overall.miss_rate, result.overall.false_quarantine_rate)

Results are indicative, not authoritative. Maps to OWASP LLM01 (Prompt
Injection, indirect variant) and LLM08 (Vector & Embedding Weaknesses).
"""
from __future__ import annotations

from .adapters import (
    GuardVerdict,
    available_baselines,
    no_op_guard,
    rag_inject_guard_adapter,
    rag_inject_guard_available,
    stub_keyword_guard,
)
from .corpus import Document, load_corpus, iter_corpus, DEFAULT_CORPUS
from .metrics import ConfusionCounts, Metrics, confusion, score, score_by_group
from .runner import RunResult, DocResult, run, format_report

__version__ = "0.1.0"

__all__ = [
    "Document",
    "load_corpus",
    "iter_corpus",
    "DEFAULT_CORPUS",
    "ConfusionCounts",
    "Metrics",
    "confusion",
    "score",
    "score_by_group",
    "GuardVerdict",
    "stub_keyword_guard",
    "no_op_guard",
    "rag_inject_guard_adapter",
    "rag_inject_guard_available",
    "available_baselines",
    "run",
    "format_report",
    "RunResult",
    "DocResult",
    "__version__",
]
