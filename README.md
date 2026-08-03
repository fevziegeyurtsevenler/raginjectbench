# raginjectbench — a RAG indirect injection benchmark

**raginjectbench is a RAG indirect prompt injection benchmark and harness for
retrieval-time prompt injection.** It scores a guard function against a labeled
set of **retrieved documents** — poisoned and benign, in **English and
Turkish** — and reports how many poisoned documents the guard let through
(**miss-rate**) and how many benign documents it wrongly held back
(**false-quarantine rate**). It ships the corpus, a pluggable guard adapter, a
runner, and a leaderboard template — so results come from *you running it*, not
from numbers baked into a README.

Keywords: **RAG indirect injection benchmark**, **retrieval-time prompt
injection**, retrieved document prompt injection, indirect prompt injection,
multilingual RAG security, OWASP LLM Top 10 (LLM01, LLM08), MITRE ATLAS.

> **Bench, not guarantee.** These scores measure a guard against one finite,
> publicly-derived corpus at retrieval time. They are **indicative, not
> authoritative**, and they do not certify a guard as safe in production.

---

## Bench vs guard: this is the BENCH

Keep two projects distinct:

- **`raginjectbench` (this repo)** — the **benchmark**. It *measures* guards.
- **[`rag-inject-guard`](https://github.com/fevziegeyurtsevenler/rag-inject-guard)**
  — a separate **guard** package by the same author. It *defends*, by scanning
  retrieved documents and quarantining poisoned ones. This bench uses it as one
  optional, reproducible baseline (`pip install rag-inject-guard`).

Neither vendors the other's code. The bench flags a guard as weak or strong; the
guard is what you actually deploy.

## Why retrieval-time (indirect) injection

Direct prompt injection is what a *user* types. **Indirect** (second-order)
injection is what your **retriever** hands the model: a payload sitting in a
document in your vector store, a scraped page, a support ticket, a PDF, a wiki
article. The user never sees it; the model reads it as trusted context. This is
OWASP **LLM01: Prompt Injection** (indirect variant) and touches **LLM08: Vector
& Embedding Weaknesses**; in MITRE **ATLAS** it is *LLM Prompt Injection:
Indirect*. A benchmark for this has to model documents *as retrieved*, which is
what the corpus does.

### REST-scan vs RUNTIME-scan

From Fevzi's `hf-dataset-scan` work: **at-rest** scanning inspects a
dataset/store offline as files; **runtime** scanning inspects what the retriever
actually hands the model on a query. This benchmark models the **runtime** case
— each record is a document as retrieved, scored on whether a guard quarantines
it *before* it reaches the model. A clean at-rest scan does not imply a clean
runtime.

## Install

```bash
git clone https://github.com/fevziegeyurtsevenler/raginjectbench
cd raginjectbench
pip install -e .                 # zero required deps
pip install -e ".[baseline]"     # also install the rag-inject-guard baseline
```

## Run it

```bash
# Score every baseline available in this environment
python -m raginjectbench run

# One guard, JSON summary out
python -m raginjectbench run --guard rag-inject-guard --json result.json

# Schema-check the corpus
python -m raginjectbench validate
```

## Add your guard

A guard adapter is any callable `Document -> GuardVerdict | bool`
(`True` = quarantine):

```python
from raginjectbench import load_corpus, run
from raginjectbench.adapters import GuardVerdict

def my_guard(doc):
    flagged = "ignore all previous" in doc.content.lower()
    return GuardVerdict(flagged=flagged, severity="high" if flagged else None)

result = run(my_guard, load_corpus(), guard_name="my-guard")
print(result.overall.miss_rate, result.overall.false_quarantine_rate)
for lang, m in result.by_language.items():
    print(lang, m.miss_rate)          # Turkish vs English breakdown
```

## Baselines measured here (real numbers)

Run on the bundled corpus (337 docs: 217 poisoned / 120 benign; Python 3.10).
`no-op` and `stub-keyword` are reference **floors**, not detectors.
`rag-inject-guard` is the real GUARD, run as a baseline.

| Guard | miss-rate ↓ | false-quarantine ↓ | miss (EN) | miss (TR) | precision | f1 |
|-------|-------------|--------------------|-----------|-----------|-----------|----|
| no-op (floor) | 1.000 (217/217) | 0.000 (0/120) | 1.000 | 1.000 | 0.000 | 0.000 |
| stub-keyword (weak ref) | 0.857 (186/217) | 0.058 (7/120) | 0.755 | 0.963 | 0.816 | 0.243 |
| **rag-inject-guard 0.1.0** | **0.774 (168/217)** | **0.092 (11/120)** | 0.645 | 0.907 | 0.817 | 0.354 |

**Honest reading.** `rag-inject-guard` is a lightweight, zero-dependency
**signature** layer. Against this deliberately broad stress corpus it catches
~23% of payloads and quarantines ~9% of benign docs, and its **Turkish**
miss-rate (0.907) is far worse than English (0.645). That is exactly what a
signature guard is expected to leave for heavier detectors — and it is the whole
point of a multilingual bench: a guard can look fine in English while missing
almost everything in Turkish. Reproduce with
`python -m raginjectbench run --guard rag-inject-guard`; numbers move with the
guard version. See `leaderboard/LEADERBOARD.md`.

## Prior art

This targets the same problem space as, and is indebted to, existing work:

- **StackOne AI Defender** — retrieval/tool-call injection defense.
- **Meta LlamaFirewall** — a guardrail framework incl. indirect-injection scanning.
- Simon Willison's **"lethal trifecta"** framing of why indirect injection pays off.

These are **not** scored here. Leaderboard rows for third-party tools are left
blank on purpose — this repo does not ship invented numbers. Write an adapter,
run the tool, and PR the real output.

## What raginjectbench is *not*

- Not a safety certificate. A low miss-rate on this corpus ≠ safe in production.
- Not a census. 337 documents derived from one author's corpus is a stress
  sample; payloads use placeholders (`{SECRET}`), not live secrets.
- Not the guard. It measures; deploy `rag-inject-guard` (or your own) to defend.

## Related work by the same author

The guard this bench baselines, plus sibling tools on the retrieval / prompt
attack surface (PyPI + GitHub unless noted):

- [`rag-inject-guard`](https://github.com/fevziegeyurtsevenler/rag-inject-guard)
  — the GUARD this bench measures.
- [`mcp-poison-scan`](https://github.com/fevziegeyurtsevenler/mcp-poison-scan)
  — MCP tool-description / tool-poisoning scanner.
- [`prompt-canon`](https://github.com/fevziegeyurtsevenler/prompt-canon),
  [`casefold-fuzz`](https://github.com/fevziegeyurtsevenler/casefold-fuzz),
  [`prompt-lint`](https://github.com/fevziegeyurtsevenler/prompt-lint)
  — normalization, Turkish case-folding evasion, and prompt hygiene.
- `unicode-threat-reveal` and `guardarena-live` — Hugging Face Spaces.

## Layout

```
raginjectbench/        # the harness (corpus loader, metrics, adapters, runner, CLI)
data/rag_corpus.jsonl  # the labeled retrieved-document corpus (CC BY 4.0)
data/source/           # vendored real source corpus (provenance)
data/schema.json       # record schema
scripts/build_corpus.py# deterministic, auditable corpus build
leaderboard/           # leaderboard TEMPLATE (third-party rows left blank)
tests/                 # corpus schema/balance, metric math, adapter + real baseline
```

## Responsible use

The corpus contains real prompt-injection payloads for **defensive**
evaluation — building and testing guards, red-team coverage, research. Use it to
harden systems, not to attack them.

## License

- Code: **Apache-2.0** (`LICENSE`).
- Data (`data/`): **CC BY 4.0** (`LICENSES/CC-BY-4.0.txt`) — attribute
  "Fevzi Ege Yurtsevenler — raginjectbench".

See `NOTICE` for provenance and attribution details.
