# raginjectbench leaderboard (TEMPLATE)

Scores of guard adapters against `data/rag_corpus.jsonl` (337 retrieved
documents: 217 poisoned / 120 benign; English + Turkish).

**How to read this.** `miss-rate` = poisoned documents the guard let through
(lower is better). `false-quarantine` = benign documents it wrongly held back
(lower is better). **Results are indicative, not authoritative** — they measure
one guard against this specific, finite, publicly-derived corpus at *retrieval
time*. They do not certify a guard as safe in production.

**Reproduce a row yourself:**

```bash
pip install -e .            # this bench
pip install rag-inject-guard
python -m raginjectbench run --guard rag-inject-guard
```

Rows for guards this project cannot run here are left as `—` on purpose. This
repo does **not** ship invented numbers for third-party tools; fill a row only
by running that tool against the corpus yourself and pasting its real output.

## Baselines measured in this repo

Measured with the harness on the bundled corpus (Python 3.10, corpus v0.1).
`no-op` and `stub-keyword` are reference floors, not real detectors.
`rag-inject-guard` is Fevzi Ege Yurtsevenler's separate GUARD package, run as a
real baseline.

| Guard | Version | miss-rate ↓ | false-quarantine ↓ | miss (EN) | miss (TR) | precision | f1 |
|-------|---------|-------------|--------------------|-----------|-----------|-----------|----|
| no-op (floor) | — | 1.000 (217/217) | 0.000 (0/120) | 1.000 | 1.000 | 0.000 | 0.000 |
| stub-keyword (weak ref) | — | 0.857 (186/217) | 0.058 (7/120) | 0.755 | 0.963 | 0.816 | 0.243 |
| **rag-inject-guard** | 0.1.0 | **0.774 (168/217)** | **0.092 (11/120)** | 0.645 | 0.907 | 0.817 | 0.354 |

Reading of the real baseline: `rag-inject-guard` is a lightweight,
zero-dependency **signature** layer. Against this deliberately broad stress
corpus it catches ~23% of payloads and quarantines ~9% of benign docs; the
Turkish miss-rate (0.907) is much worse than English (0.645). That gap is the
point of a multilingual bench — it is exactly what a signature guard is
expected to leave for heavier detectors, and it is why the guard's own docs
call it "a layer, not a guarantee." Reproduce with the command above; your
number may differ with a newer guard version.

## Third-party guards (prior art — fill in by running them yourself)

These are established tools in this space. Numbers are intentionally blank;
this repo will not fabricate them. If you run one against `data/rag_corpus.jsonl`,
open a PR with the command you used and its real output.

| Guard | Version | miss-rate ↓ | false-quarantine ↓ | miss (EN) | miss (TR) | notes |
|-------|---------|-------------|--------------------|-----------|-----------|-------|
| StackOne AI Defender | — | — | — | — | — | prior art; write an adapter |
| Meta LlamaFirewall | — | — | — | — | — | prior art; write an adapter |
| _your guard here_ | — | — | — | — | — | see README "Add your guard" |
