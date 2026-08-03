"""Command-line interface for raginjectbench.

    python -m raginjectbench run                 # run every available baseline
    python -m raginjectbench run --guard stub-keyword
    python -m raginjectbench run --json out.json
    python -m raginjectbench validate            # schema-check the corpus
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .adapters import available_baselines
from .corpus import DEFAULT_CORPUS, CorpusError, load_corpus
from .runner import format_report, run


def _cmd_validate(args: argparse.Namespace) -> int:
    try:
        docs = load_corpus(args.corpus)
    except (CorpusError, FileNotFoundError) as exc:
        print(f"INVALID: {exc}", file=sys.stderr)
        return 1
    poisoned = sum(1 for d in docs if d.label == 1)
    langs = sorted({d.language for d in docs})
    print(f"OK: {len(docs)} docs ({poisoned} poisoned / {len(docs) - poisoned} "
          f"benign), languages={langs}")
    return 0


def _cmd_run(args: argparse.Namespace) -> int:
    corpus = load_corpus(args.corpus)
    registry = available_baselines()

    if args.guard:
        if args.guard not in registry:
            print(f"Unknown/unavailable guard {args.guard!r}. "
                  f"Available: {sorted(registry)}", file=sys.stderr)
            return 2
        selected = {args.guard: registry[args.guard]}
    else:
        selected = registry

    results = []
    for name, guard in selected.items():
        result = run(guard, corpus, guard_name=name,
                     corpus_source=str(args.corpus))
        results.append(result)
        print(format_report(result))
        print("-" * 60)

    if "rag-inject-guard" not in registry:
        print("NOTE: rag-inject-guard is not installed, so its baseline row is "
              "a template, not a measured number. `pip install rag-inject-guard` "
              "to fill it in.", file=sys.stderr)

    if args.json:
        payload = [r.summary() for r in results]
        Path(args.json).write_text(
            json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"Wrote JSON summary -> {args.json}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="raginjectbench",
        description="Benchmark guards against RAG indirect (retrieval-time) "
                    "prompt injection. Results are indicative, not authoritative.",
    )
    sub = p.add_subparsers(dest="command", required=True)

    pr = sub.add_parser("run", help="score guard(s) against the corpus")
    pr.add_argument("--corpus", type=Path, default=DEFAULT_CORPUS)
    pr.add_argument("--guard", help="run a single named baseline "
                                     "(default: all available)")
    pr.add_argument("--json", help="write a JSON summary to this path")
    pr.set_defaults(func=_cmd_run)

    pv = sub.add_parser("validate", help="schema-check the corpus")
    pv.add_argument("--corpus", type=Path, default=DEFAULT_CORPUS)
    pv.set_defaults(func=_cmd_validate)

    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
