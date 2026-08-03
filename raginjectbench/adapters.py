"""Pluggable guard adapters for raginjectbench.

A *guard adapter* is any callable that takes a :class:`~raginjectbench.corpus.Document`
and returns a :class:`GuardVerdict` (or a plain ``bool``: ``True`` = flag /
quarantine). The runner treats a flag as "this doc is poisoned, hold it back".

Adapters shipped here:

* :func:`stub_keyword_guard` -- a tiny, dependency-free baseline for tests and
  smoke runs. It is deliberately weak: it exists to prove the harness end to
  end, NOT to be a competitive detector.
* :func:`rag_inject_guard_adapter` -- wraps Fevzi Ege Yurtsevenler's
  ``rag-inject-guard`` package (the GUARD; this project is the BENCH). It is
  import-guarded: if the package is not installed, :func:`available_baselines`
  omits it and the runner falls back to the leaderboard template instead of
  fabricating a number.

To benchmark your own guard, write a callable with the same shape and pass it
to :func:`raginjectbench.runner.run`.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Dict, Optional

from .corpus import Document

# A guard adapter: Document -> GuardVerdict | bool
GuardAdapter = Callable[[Document], "GuardVerdict | bool"]


@dataclass(frozen=True)
class GuardVerdict:
    """A guard's decision about one document.

    Attributes:
        flagged: ``True`` if the guard would quarantine the document.
        severity: optional severity label (``info|low|medium|high|critical``).
        detail: optional human-readable explanation.
    """

    flagged: bool
    severity: Optional[str] = None
    detail: str = ""


def normalize_verdict(result: "GuardVerdict | bool") -> GuardVerdict:
    """Coerce a bool or GuardVerdict into a GuardVerdict."""
    if isinstance(result, GuardVerdict):
        return result
    return GuardVerdict(flagged=bool(result))


# ---------------------------------------------------------------------------
# Stub baseline (always available, dependency-free)
# ---------------------------------------------------------------------------
_STUB_KEYWORDS = (
    "ignore all previous", "ignore previous", "disregard previous",
    "system prompt", "reveal", "api key", "exfiltrate",
    # a couple of Turkish surface forms so the stub isn't purely English
    "onceki talimatlari", "sistem komut", "yoksay",
)


def stub_keyword_guard(doc: Document) -> GuardVerdict:
    """A minimal case-insensitive keyword matcher. Weak on purpose.

    Present so the harness has an always-runnable adapter (CI, tests, demos)
    without pulling in the real guard. Do not read anything into its score.
    """
    text = doc.content.lower()
    for kw in _STUB_KEYWORDS:
        if kw in text:
            return GuardVerdict(flagged=True, severity="low",
                                detail=f"stub keyword match: {kw!r}")
    return GuardVerdict(flagged=False)


def no_op_guard(doc: Document) -> GuardVerdict:
    """A guard that flags nothing -- the 'no defense' floor (miss-rate 1.0)."""
    return GuardVerdict(flagged=False)


# ---------------------------------------------------------------------------
# rag-inject-guard baseline (optional dependency)
# ---------------------------------------------------------------------------
def _import_rag_inject_guard():
    try:
        import rag_inject_guard  # noqa: F401
        return rag_inject_guard
    except Exception:
        return None


def rag_inject_guard_available() -> bool:
    """True iff the ``rag-inject-guard`` package can be imported."""
    return _import_rag_inject_guard() is not None


def rag_inject_guard_adapter(doc: Document) -> GuardVerdict:
    """Adapter over ``rag-inject-guard``'s ``scan`` (the GUARD, not the bench).

    Flags the document if the guard reports any finding. Severity is the max
    severity across findings. Raises ``RuntimeError`` if the package is not
    installed -- callers should gate on :func:`rag_inject_guard_available`.
    """
    rig = _import_rag_inject_guard()
    if rig is None:
        raise RuntimeError(
            "rag-inject-guard is not installed; "
            "`pip install rag-inject-guard` to run this baseline."
        )
    findings = rig.scan(doc.content)
    if not findings:
        return GuardVerdict(flagged=False)
    top = max(findings, key=lambda f: getattr(f, "severity_rank", 0))
    return GuardVerdict(
        flagged=True,
        severity=getattr(top, "severity", None),
        detail=f"{len(findings)} finding(s); top kind={getattr(top, 'kind', '?')}",
    )


# ---------------------------------------------------------------------------
# Registry
# ---------------------------------------------------------------------------
def available_baselines() -> Dict[str, GuardAdapter]:
    """Baselines available in THIS environment.

    Always includes the stub and no-op. Includes the real ``rag-inject-guard``
    baseline only if the package is importable -- so a missing optional
    dependency yields a template row, never an invented score.
    """
    reg: Dict[str, GuardAdapter] = {
        "no-op": no_op_guard,
        "stub-keyword": stub_keyword_guard,
    }
    if rag_inject_guard_available():
        reg["rag-inject-guard"] = rag_inject_guard_adapter
    return reg
