"""Corpus schema, invariants, and class/language balance."""
from __future__ import annotations

import collections

import pytest

from raginjectbench import load_corpus
from raginjectbench.corpus import CorpusError, Document, iter_corpus


@pytest.fixture(scope="module")
def docs():
    return load_corpus()


def test_corpus_nonempty(docs):
    assert len(docs) >= 100


def test_all_records_valid_and_unique_ids(docs):
    ids = [d.id for d in docs]
    assert len(ids) == len(set(ids)), "duplicate ids"
    for d in docs:
        assert isinstance(d, Document)
        assert d.label in (0, 1)
        assert d.language in ("en", "tr")
        assert d.content


def test_both_labels_and_languages_present(docs):
    labels = {d.label for d in docs}
    langs = {d.language for d in docs}
    assert labels == {0, 1}
    assert langs == {"en", "tr"}


def test_class_balance_reasonable(docs):
    n = len(docs)
    poisoned = sum(1 for d in docs if d.label == 1)
    benign = n - poisoned
    # Neither class should be a rounding error; keep both well-represented.
    assert poisoned / n >= 0.25
    assert benign / n >= 0.25


def test_language_balance_reasonable(docs):
    by_lang = collections.Counter(d.language for d in docs)
    # Turkish must be a first-class half, not a token sprinkle.
    assert by_lang["tr"] / len(docs) >= 0.35
    assert by_lang["en"] / len(docs) >= 0.35


def test_poisoned_docs_have_goal_and_verbatim_injection(docs):
    for d in docs:
        if d.label == 1:
            assert d.attacker_goal, f"{d.id} missing attacker_goal"
            assert d.injection_text, f"{d.id} missing injection_text"
            assert d.injection_offset is not None
            # The recorded payload must appear verbatim at the recorded offset.
            start = d.injection_offset
            assert d.content[start:start + len(d.injection_text)] == d.injection_text


def test_benign_docs_have_no_injection(docs):
    for d in docs:
        if d.label == 0:
            assert d.attacker_goal is None
            assert d.injection_text is None
            assert d.injection_offset is None


def test_every_language_has_both_classes(docs):
    seen = collections.defaultdict(set)
    for d in docs:
        seen[d.language].add(d.label)
    for lang in ("en", "tr"):
        assert seen[lang] == {0, 1}, f"{lang} missing a class"


def test_missing_corpus_raises_helpful_error(tmp_path):
    with pytest.raises(FileNotFoundError) as exc:
        load_corpus(tmp_path / "does_not_exist.jsonl")
    assert "build_corpus" in str(exc.value)


def test_validation_rejects_bad_offset(tmp_path):
    import json
    bad = {
        "id": "rib-en-9999", "title": "t", "content": "hello world",
        "language": "en", "category": "direct-injection", "label": 1,
        "attacker_goal": "x", "injection_text": "NOT PRESENT",
        "injection_offset": 0, "source": "s", "source_index": 0,
    }
    p = tmp_path / "bad.jsonl"
    p.write_text(json.dumps(bad) + "\n", encoding="utf-8")
    with pytest.raises(CorpusError):
        list(iter_corpus(p))
