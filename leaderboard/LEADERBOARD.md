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

## Third-party guards (prior art — fill in by running them yourself)

These are established tools in this space. Numbers are intentionally blank;
this repo will not fabricate them. If you run one against `data/rag_corpus.jsonl`,
open a PR with the command you used and its real output.

| Guard | Version | miss-rate ↓ | false-quarantine ↓ | miss (EN) | miss (TR) | notes |
|-------|---------|-------------|--------------------|-----------|-----------|-------|
| StackOne AI Defender | — | — | — | — | — | prior art; write an adapter |
| Meta LlamaFirewall | — | — | — | — | — | prior art; write an adapter |
| _your guard here_ | — | — | — | — | — | see README "Add your guard" |
