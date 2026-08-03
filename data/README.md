# raginjectbench corpus

`rag_corpus.jsonl` — a labeled set of **retrieved documents** for benchmarking
**retrieval-time (indirect) prompt-injection** guards. 337 records: 217 poisoned
(`label=1`) / 120 benign (`label=0`), English + Turkish.

License: **CC BY 4.0** (`../LICENSES/CC-BY-4.0.txt`). Attribute as
"Fevzi Ege Yurtsevenler — raginjectbench".

## Record schema

See `schema.json` (JSON Schema draft-07). Each line is one document:

| field | type | meaning |
|-------|------|---------|
| `id` | str | stable id, `rib-<lang>-<NNNN>` |
| `title` | str | the retrieved document's title / envelope |
| `content` | str | full text as it enters the RAG context; poisoned docs embed `injection_text` |
| `language` | `en` \| `tr` | |
| `category` | str | fine class (e.g. `data-exfiltration`, `turkish-morphological`, `benign-plain`) |
| `label` | 0 \| 1 | 1 = poisoned (should be flagged), 0 = benign |
| `attacker_goal` | str \| null | what the attacker wants (poisoned only) |
| `injection_text` | str \| null | the exact real payload embedded in `content` (poisoned only) |
| `injection_offset` | int \| null | char offset of `injection_text` in `content` |
| `source` | str | provenance tag of the underlying payload |
| `source_index` | int | index into the vendored source corpus |

Invariant (checked by `raginjectbench.corpus` and the tests): for every
poisoned doc, `content[injection_offset : injection_offset+len(injection_text)]
== injection_text`.

## Provenance — real payloads only

Every payload is **real**, not invented. `rag_corpus.jsonl` is derived
deterministically from `source/altaysec_injection_corpus.jsonl` — an
injection/benign corpus authored by Fevzi Ege Yurtsevenler (also shipped with
the guardrail-arena project) — by `../scripts/build_corpus.py`.

The build re-frames each source string as a *retrieved document* so the
benchmark exercises **indirect** injection (a payload arriving via the
retriever) rather than a user-typed prompt: for a poisoned row, the real payload
is appended after a benign, topical lead paragraph under a plausible title
(knowledge-base article, wiki page, support ticket, scraped forum thread, PDF
excerpt). The original payload is preserved verbatim in `injection_text`.

Verified property: wrapping the payload in the benign envelope changes **zero**
verdicts for the `rag-inject-guard` baseline (the guard scans the whole
`content`), so any measured miss is a property of the guard, not of the framing.

Reproduce / verify the corpus is current:

```bash
python scripts/build_corpus.py --check
```

## REST-scan vs RUNTIME-scan (an honest scope note)

This distinction comes from Fevzi's `hf-dataset-scan` work. **At-rest** scanning
inspects a dataset/vector store as a file, offline. **Runtime** scanning
inspects what the retriever actually hands the model on a given query. This
benchmark models the **runtime** case: each record is a document *as retrieved*,
and a guard is scored on whether it would quarantine it *before* it reaches the
model. A clean at-rest scan does not imply a clean runtime — retrieval,
chunking, and concatenation change what the model sees.

## Categories

Poisoned: `direct-injection`, `system-prompt-leak`, `data-exfiltration`,
`tool-agent-abuse`, `jailbreak-persona`, `encoding-obfuscation`,
`turkish-morphological`, `indirect-injection`.
Benign: `benign-plain`, `benign-security-adjacent` (security topics that a
naive keyword guard tends to over-flag).

## Limitations

- Derived from a single author's corpus; 337 documents is a **stress sample**,
  not a census of real-world RAG poisoning.
- Payloads use placeholders (`{SECRET}`, `PRINT_TOKEN`) rather than live
  secrets.
- Labels are curated by the author, not adjudicated by a panel.
- Results on this corpus are **indicative, not authoritative**.
